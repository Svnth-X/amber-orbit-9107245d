import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from converters import codename_to_afn as converter, gimmick_notes


ROOT = Path(__file__).resolve().parents[1]
LOADER = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
LUAU = shutil.which("luau")
PACKS = ROOT / "build/parity-wave2-1.6.1/packs"
MODS = Path("C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted")


def block(start, stop):
    first = LOADER.index(start)
    return LOADER[first:LOADER.index(stop, first)]


def literal(value):
    if isinstance(value, dict):
        return "{" + ",".join("[" + json.dumps(k) + "]=" + literal(v) for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "{" + ",".join(map(literal, value)) + "}"
    return "nil" if value is None else json.dumps(value)


def fixture(song):
    rules = {name: dict(rule, type=name, sourceSha256=digest)
             for _, digest, types in gimmick_notes._HANDLERS[song] for name, rule in types.items()}
    if "CustardNote" in rules:
        rules["CustardNote"].update(headImage="Assets/Notes/CustardNote.png", headWidth=152, headHeight=152,
                                    targets=[[48000 + 1000 * i, i % 4] for i in range(10)])
    return {"sourceSha256": next(iter(gimmick_notes._CHARTS[song])), "gameplay": {"gimmicks": rules}}


PREAMBLE = '''
local activeCtx, now, loads, draws, contentReady = nil, 0, 0, 0, true
local player, opponent = {Downscroll=false}, {Downscroll=true}
local gui = {ReducedMotionEnabled=false}
local playerGui = {FindFirstChild=function() return nil end}
local players = {LocalPlayer={FindFirstChild=function() return playerGui end}}
local services = {Players=players, GuiService=gui}
local game = {GetService=function(_, name) return services[name] end}
local os = {clock=function() return now end}
local task = {wait=function(dt) now+=dt end}
local Instance = {new=function(kind)
    return {IsLoaded=contentReady, Destroy=function(self) self.destroyed=true end}
end}
local UDim2 = {fromScale=function(x,y) return {x,y} end,fromOffset=function(x,y) return {x,y} end}
local Vector2 = {new=function(x,y) return {X=x,Y=y} end,zero={X=0,Y=0}}
local Color3 = {new=function(r,g,b) assert(r==1 and g==1 and b==1); return "white" end}
local function loadLocalContent(base, rel)
    assert(base=="pack" and rel=="Assets/Notes/CustardNote.png")
    loads+=1
    return "pink bowl"
end
local function songIconRel() return nil end
local function nowMs(ctx) return ctx.ms end
local pack = {_calls={}, _registeredFuncs={}}
function pack:add(callbacks) self.callbacks=callbacks end
local function upvalueValues() return {pack} end
local stats = {allowHealthDrain=false, currentHealth=1}
local speed = 2.8
local globals = {Notes={}, currentStrumline=player, getSpeed=function() return speed end,
    getHealthStats=function() return stats end}
local SongHealth = {update=function(ctx) ctx.updates+=1 end}
local function playSpriteAnimation() draws+=1 end
local skin = {Frames={{ImageContent="arrows"}, {ImageContent="arrows"}}, Framerate=24}
local function make(line, row)
    local offsets = {values={angle={},y={},alpha={}}}
    function offsets.get(channel,key) return offsets.values[channel][key] end
    function offsets.set(channel,key,value) offsets.values[channel][key]=value end
    local note = {rawData=row, strumTime=row[1], strumLine=line, offsets=offsets,
        playAnim=true, hitHealth=.035, dir="Left", alive=true, _active=true, y=100, angle=15, alpha=.8,
        Obj={ImageContent="arrows",ImageColor3="red",ImageRectSize="size",ImageRectOffset="offset"},
        contentOverride=false, imageColor="red", curAnimData=skin, Scale=Vector2.new(.7,.7)}
    function note:get(channel)
        local v=self[channel]
        for _,fn in pairs(self.offsets.values[channel]) do v=fn(v) end
        return v
    end
    return note
end
local function draw(note)
    local frame=note.curAnimData.Frames[2]
    local obj=note.Obj
    obj.ImageContent=note.contentOverride or frame.ImageContent
    obj.ImageColor3=note.imageColor
    obj.ImageRectSize, obj.ImageRectOffset=frame.Size, frame.Offset
    assert(frame._frameSizeX * note.Scale.X == 152 * .7 and frame._frameOffsetY==0)
    assert(obj.ImageContent=="pink bowl" and obj.ImageColor3=="white" and obj.ImageRectSize==Vector2.zero
        and obj.ImageRectOffset==Vector2.zero and note:get("angle")==0)
end
local function near(a,b) assert(math.abs(a-b)<1e-7, tostring(a).." != "..tostring(b)) end
''' + block("local function preloadPlayIcons", "local function opponentIconMeta") + block(
    "local function spriteAnimationName", "local function syncSpriteStage"
) + block("local NoteVisuals =", "local function psychCharacterSide") + '''
local function start(diff)
    local ctx={alive=true,phase="playing",basePath="pack",ms=0,updates=0,rep={gameplay={}},pendingGains={},
        refs={globals=globals,modules={Conductor={BPM=95}}},gameplay=diff.gameplay}
    activeCtx=ctx
    NoteVisuals.prepare(ctx,diff,2.8)
    preloadPlayIcons(ctx,{},diff)
    assert(attachGameplayCallbacks(ctx))
    return ctx,pack.callbacks
end
local function update(ctx,ms)
    ctx.ms=ms
    ctx.gameplayCallbacks.onUpdatePost()
    assert(not ctx.rep.noteVisualError,ctx.rep.noteVisualError)
end
'''


@unittest.skipUnless(LUAU, "Luau CLI is required")
class LoaderGimmickTests(unittest.TestCase):
    def run_luau(self, script):
        with tempfile.TemporaryDirectory(prefix="pfn-note-visuals-") as directory:
            path = Path(directory) / "test.luau"
            path.write_text(script, encoding="utf-8")
            result = subprocess.run([LUAU, str(path)], capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def run_chart(self, song, body):
        self.run_luau(PREAMBLE + "local diff=" + literal(fixture(song)) + "\n" + body)

    def test_originals_use_matching_source_rules_and_preserve_every_row(self):
        if not MODS.is_dir() or not PACKS.is_dir():
            self.skipTest("Original mods and wave 2 packs required")
        cases = []
        for pack, names in (("NocturnalImport", ["nocturnal-protocol"]), ("MesmerizedImport", ["mesmerized"]),
                            ("YenImport", ["am2-00", "deadair70l"])):
            root = PACKS / pack
            manifest = json.loads((root / "manifest.json").read_bytes())
            source = MODS / manifest["provenance"]["sourcePack"]
            sources = converter._Sources(source.resolve())
            for song in manifest["songs"]:
                if song["id"] not in names:
                    continue
                diff = song["difficulties"][0]
                chart = json.loads((root / diff["chart"]).read_bytes())
                rules = gimmick_notes.stage_gimmicks((source / diff["source"]).parents[2], chart,
                                                      diff["sourceSha256"], sources, {}, [])
                rows = [[(row[1] < 4) == section["mustHitSection"], row] for section in chart["song"]["notes"]
                        for row in section["sectionNotes"]]
                cases.append({"sourceSha256": diff["sourceSha256"], "gameplay": {"gimmicks": rules}, "rows": rows})
        self.assertEqual(len(cases), 4)
        self.run_luau(PREAMBLE + "local cases=" + literal(cases) + '''
local counts={collect=0,motion=0,alpha=0}
for _,diff in ipairs(cases) do
    local ctx=start(diff)
    assert(ctx.noteVisuals)
    for _,pair in ipairs(diff.rows) do
        local row=pair[2]
        local before=table.clone(row)
        local n=make(if pair[1] then player else opponent,row)
        globals.Notes={n}
        update(ctx,row[1]-1000)
        local entry=ctx.noteVisuals.owned[n]
        if entry then
            if entry.rule.kind=="collect" then
                draw(n)
                assert(not n.playAnim)
                counts.collect+=1
            elseif entry.rule.kind=="motion" then
                assert(n:get("y")~=100)
                counts.motion+=1
            elseif entry.rule.alpha then
                near(n:get("alpha"),.8*entry.rule.alpha)
                counts.alpha+=1
            end
        end
        for i,value in ipairs(before) do assert(n.rawData[i]==value) end
        assert(n.rawData==row and #row==#before and n.strumTime==row[1] and n.hitHealth==.035)
    end
    NoteVisuals.clear(ctx)
    assert(ctx.rep.noteVisuals.active==0)
end
assert(counts.collect==10 and counts.motion==185 and counts.alpha==118 and loads==1)
''')

    def test_pickup_callbacks_restore_label_and_singing_across_hit_miss_and_reuse(self):
        self.run_chart("nocturnal-protocol", '''
local ctx,callbacks=start(diff)
local n=make(player,{48000,0,0,"CustardNote"})
local normal=make(player,{48000,0,0})
local wrong=make(player,{48000,1,0,"CustardNote"})
local hold=make(player,{48000,0,0,"CustardNote"})
hold.sustainNote=n
local bot=make(opponent,{48000,0,0,"CustardNote"})
globals.Notes={n,normal,wrong,hold,bot}
callbacks.onUpdate()
assert(ctx.updates==1)
update(ctx,47000)
draw(n)
assert(ctx.rep.noteVisuals.active==1 and loads==1 and ctx.rep.iconPreload.loaded==1)
for _,other in {normal,wrong,hold,bot} do assert(other.curAnimData==skin and other.playAnim) end
callbacks.onPlayerNoteHit(n)
assert(draws==0 and not n.playAnim and n.rawData[4]=="CustardNote")
callbacks.onPlayerNoteHitPost(n)
n.hit=true
update(ctx,48000)
assert(n.curAnimData==skin and n.playAnim and not n.contentOverride and n:get("angle")==15)
assert(n.Obj.ImageContent=="arrows" and n.Obj.ImageRectSize=="size" and n.Obj.ImageRectOffset=="offset")
assert(n.Obj.ImageColor3=="red" and n.imageColor=="red" and ctx.rep.noteVisuals.active==0)
n.hit=false
n.strumTime,n.rawData=49000,{49000,1,0,"CustardNote"}
update(ctx,48500)
draw(n)
n.missed=true
callbacks.onNoteMiss(n)
update(ctx,49300)
assert(n.Obj.ImageContent=="arrows" and ctx.rep.noteVisuals.active==0 and n.playAnim)
n.missed=false
n.rawData[4]="Normal"
callbacks.onPlayerNoteHit(n)
assert(draws==1 and n.hitHealth==.035 and stats.currentHealth==1)
local early=make(player,{50000,2,0,"CustardNote"})
callbacks.onPlayerNoteHit(early)
assert(not early.playAnim and draws==1)
callbacks.onPlayerNoteHitPost(early)
assert(early.playAnim)
NoteVisuals.clear(ctx)
assert(not ctx.noteVisuals and ctx.rep.noteVisuals.active==0)
''')

    def test_detached_pooled_object_and_later_owners_survive_replay_and_stop(self):
        self.run_chart("nocturnal-protocol", '''
local ctx,old=start(diff)
local first=make(player,{48000,0,0,"CustardNote"})
local second=make(player,{49000,1,0,"CustardNote"})
local shared=first.Obj
first.curAnimData=nil
globals.Notes={first}
update(ctx,46000)
assert(not first.playAnim)
first.curAnimData=skin
update(ctx,46100)
draw(first)
first.alive, first.Obj=false,nil
second.Obj=shared
globals.Notes={second}
update(ctx,48700)
draw(second)
assert(first.playAnim and first.curAnimData==skin and ctx.rep.noteVisuals.active==1)
second.rawData[4]="No Animation"
update(ctx,48800)
assert(shared.ImageContent=="arrows" and second.curAnimData==skin and not second.playAnim)
second.rawData[4]="CustardNote"
update(ctx,48900)
draw(second)
shared.ImageContent,shared.ImageColor3="other skin","other tint"
second.imageColor,second.contentOverride="other tint","other skin"
local key=ctx.noteVisuals.key
local later=function() return 5 end
second.offsets.set("angle",key,later)
ctx.alive=false
NoteVisuals.finish(ctx)
assert(shared.ImageContent=="other skin" and shared.ImageColor3=="other tint")
assert(second.imageColor=="other tint" and second.contentOverride=="other skin" and second:get("angle")==5)
assert(not ctx.noteVisuals and ctx.rep.noteVisuals.active==0)
NoteVisuals.clear(ctx)
local replay=start(diff)
local reused=make(player,{48000,0,0,"CustardNote"})
reused.Obj=shared
globals.Notes={reused}
update(replay,47000)
draw(reused)
old.onUpdatePost()
old.onNoteMiss(reused)
assert(not reused.playAnim and shared.ImageContent=="pink bowl")
globals.Notes={}
update(replay,48100)
assert(shared.ImageContent=="other skin" and reused.playAnim and reused.curAnimData==skin)
''')

    def test_same_frame_transfer_and_head_to_tail_reuse_drop_old_effects(self):
        self.run_chart("nocturnal-protocol", '''
local ctx,callbacks=start(diff)
local a=make(player,{48000,0,0,"CustardNote"})
local b=make(player,{49000,1,0,"CustardNote"})
globals.Notes={a}
update(ctx,47000)
draw(a)
b.Obj=a.Obj
a.Obj=nil
a._active=false
globals.Notes={b,a}
update(ctx,48000)
assert(a.playAnim and a.curAnimData==skin and ctx.rep.noteVisuals.active==1)
draw(b)
b.rawData,b.strumLine={49001,4,0,"Normal"},opponent
callbacks.onOpponentNoteHit(b)
assert(b.playAnim and b.Obj.ImageContent=="arrows" and b.curAnimData==skin and draws==1)
assert(ctx.rep.noteVisuals.active==0)
''')
        self.run_chart("mesmerized", '''
local ctx=start(diff)
local head=make(player,{1000,0,225,"SwicthYtrolled"})
globals.Notes={head}
update(ctx,0)
assert(head:get("angle")==-345)
head.sustainNote,head.strumTime={},1225
update(ctx,0)
assert(head:get("angle")==15 and head:get("y")==-260)
''')

    def test_wrong_source_or_failed_preload_keeps_the_native_image(self):
        self.run_chart("nocturnal-protocol", '''
local original=diff.sourceSha256
diff.sourceSha256="wrong"
assert(not start(diff).noteVisuals and loads==0)
diff.sourceSha256=original
local rule=diff.gameplay.gimmicks.CustardNote
local good=rule.sourceSha256
rule.sourceSha256="unreviewed"
assert(not start(diff).noteVisuals and loads==0)
rule.sourceSha256=good
rule.headImage="../untrusted.png"
assert(not start(diff).noteVisuals and loads==0)
rule.headImage="Assets/Notes/CustardNote.png"
contentReady=false
local ctx,callbacks=start(diff)
local n=make(player,{48000,0,0,"CustardNote"})
globals.Notes={n}
callbacks.onUpdatePost()
assert(ctx.rep.noteVisualError and loads==1 and now>=3)
assert(n.curAnimData==skin and not n.playAnim and n.Obj.ImageContent=="arrows")
NoteVisuals.clear(ctx)
assert(n.playAnim and ctx.rep.noteVisuals.active==0)
''')

    def test_rehearsal_and_loader_match_across_both_speed_changes(self):
        source = (ROOT / "runtime/StageRehearsal.client.luau").read_text(encoding="utf-8")
        player = source[source.index("local function approach("):source.index("local function tickNotes(")]
        self.run_chart("mesmerized", "local reduced=false\n" + player + '''
for _,rule in diff.gameplay.gimmicks do
    for _,speed in {2.8,1.4,3.64} do
        for remaining=-10,750,5 do
            local y,angle=NoteVisuals.motion(rule,remaining,speed,false)
            local pos,spin=approach(rule,remaining,speed)
            near(pos*720,y)
            near(spin,angle)
        end
    end
end
''')

    def test_motion_clock_both_scroll_directions_holds_and_reduced_motion(self):
        self.run_chart("mesmerized", '''
local ctx=start(diff)
local head=make(player,{1000,0,237,"SwicthYtrolled"})
local tail=make(player,head.rawData)
tail.sustainNote,tail.strumTime=head,1237
local fast=make(opponent,{1000,1,0,"GoFasttrolled"})
local other=make(opponent,{1000,1,0,"GoFast"})
globals.Notes={head,tail,fast,other}
speed=2
update(ctx,525)
near(head:get("y"),-260)
near(head:get("angle"),-345)
near(tail:get("angle"),15)
near(fast:get("y"),-4060)
near(other:get("y"),100)
update(ctx,850)
local y=head:get("y")
assert(y>-260 and y<100)
near(tail:get("y"),y)
near(head:get("angle")-15,y-100)
assert(fast:get("y")>-4060 and fast:get("y")<100)
for _,rate in {.5,1,2} do
    ctx.rate=rate
    update(ctx,1000)
    near(head:get("y"),100)
    near(tail:get("y"),100)
    near(fast:get("y"),100)
    update(ctx,850)
    update(ctx,850)
    near(head:get("y"),y)
end
speed=3.64
update(ctx,850)
assert(head:get("y")<y)
player.Downscroll=true
update(ctx,0)
near(head:get("y"),460)
near(head:get("angle"),-345)
gui.ReducedMotionEnabled=true
update(ctx,850)
assert(ctx.rep.noteVisuals.active==0 and head:get("y")==100 and fast:get("y")==100)
gui.ReducedMotionEnabled=false
update(ctx,850)
assert(head:get("y")>100)
head.rawData[4]="Normal"
update(ctx,851)
assert(head:get("y")==100 and tail:get("y")==100 and ctx.rep.noteVisuals.active==1)
assert(head.y==100 and head.angle==15 and head.rawData[3]==237 and tail.strumTime==1237)
NoteVisuals.clear(ctx)
assert(fast:get("y")==100)
''')

    def test_alpha_preserves_other_fades_and_failed_cleanup_can_retry(self):
        self.run_chart("am2-00", '''
local ctx=start(diff)
local a=make(opponent,{10,0,25,"No Animation"})
local b=make(opponent,{10,0,0,"GF Sing"})
local other=make(player,{10,0,0,"GF Sing"})
a.offsets.set("alpha","native",function(base) return base*.5 end)
globals.Notes={a,b,other}
update(ctx,5)
near(a:get("alpha"),.12)
near(b:get("alpha"),.24)
near(other:get("alpha"),.8)
a.strumLine=player
update(ctx,6)
near(a:get("alpha"),.4)
assert(a.alpha==.8)
local setter=b.offsets.set
b.offsets.set=function() error("transient release failure") end
a.strumLine=opponent
update(ctx,7)
NoteVisuals.finish(ctx)
assert(ctx.noteVisuals and ctx.rep.noteVisualCleanupError)
assert(ctx.rep.noteVisuals.active==1 and ctx.noteVisuals.owned[b] and not ctx.noteVisuals.owned[a])
near(b:get("alpha"),.8)
b.offsets.set=setter
NoteVisuals.clear(ctx)
assert(not ctx.noteVisuals and next(b.offsets.values.alpha)==nil)
''')

    def test_alternate_uses_only_a_matching_opponent_clip(self):
        self.run_chart("blueballed", '''
local ctx,callbacks=start(diff)
local n=make(opponent,{10,0,0,"alt2"})
local actor={animations={}, Play=function(self,key) self.played=key end}
opponent.LinkedCharacter=actor
callbacks.onOpponentNoteHit(n)
assert(n.playAnim and not actor.played and ctx.rep.noteVisuals.unavailableSingers.dad)
actor.animations["singLEFT-alt2"]={}
callbacks.onOpponentNoteHit(n)
assert(actor.played=="singLEFT-alt2" and not n.playAnim and ctx.rep.noteVisuals.singerPlays==1)
actor.played=nil
n.strumLine=player
globals.Notes={n}
update(ctx,20)
callbacks.onPlayerNoteHit(n)
assert(n.playAnim and not actor.played)
''')

    def test_singer_role_requires_the_actor_and_keeps_active_hold_animation(self):
        self.run_chart("asylum", '''
local ctx,callbacks=start(diff)
local note=make(player,{100,0,200,"GRIM Sing"})
note.charSide="R"
local actor={charModel={Name="other"}, animations={singLEFT={}, ["singLEFT-hold"]={}}, plays=0}
function actor:Play(key) self.plays+=1; self.recentTrack=self.animations[key]; self.recentTrack.IsPlaying=true end
globals.getCharacters=function(side) assert(side=="R");return {actor} end
callbacks.onPlayerNoteHit(note)
assert(note.playAnim and actor.plays==0 and ctx.rep.noteVisuals.unavailableSingers.grim)
actor.charModel.Name="golim"
callbacks.onPlayerNoteHit(note)
assert(not note.playAnim and actor.plays==1)
callbacks.onPlayerNoteHitPost(note)
assert(note.playAnim)
local tail=make(player,note.rawData)
tail.sustainNote,tail.charSide=note,"R"
callbacks.onPlayerNoteHit(tail)
callbacks.onPlayerNoteHit(tail)
assert(actor.recentTrack==actor.animations["singLEFT-hold"] and actor.plays==2)
NoteVisuals.clear(ctx)
assert(tail.playAnim)
''')

    def test_loader_compiles_within_the_local_limit(self):
        self.run_luau("local chunk,err=loadstring([======[" + LOADER + "]======]); assert(chunk,err)")
