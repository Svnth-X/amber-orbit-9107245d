-- Run on the Studio client after the first track loads. Returns counts and any failed chart checks.
local Players = game:GetService("Players")
local HttpService = game:GetService("HttpService")
local RunService = game:GetService("RunService")
local player = Players.LocalPlayer
local library = player.PlayerScripts.PFNStagePlayer.Rehearsal
local gui = player.PlayerGui.StageRehearsal
local bus = gui.Control
local stage = gui.Backdrop.Stage
local world = stage.Room.WorldModel
local audio = game:GetService("SoundService").RehearsalMusic
local stats = game:GetService("Stats")
local firstCharacter = player.Character
local results = {
    checks = 0, charts = 0, swaps = 0, videos = 0, pages = 0, sounds = 0, pilots = 0,
    images = 0, visibleImages = 0, beyondRecording = 0, otherBranch = 0, endings = 0, errors = {},
    background = 0, frameSamples = 0, pilotPages = 0, measuredMB = {}, specialRules = 0, pickups = {},
}

local function check(ok, reason)
    results.checks += 1
    if not ok then table.insert(results.errors, `{gui:GetAttribute("TrackIndex")} {reason}`) end
end

local function draw(action, value)
    bus:Fire(action, value)
    RunService.PreRender:Wait()
    RunService.PreRender:Wait()
end

local function checkGround()
    local humanoid = firstCharacter:FindFirstChildOfClass("Humanoid")
    check(player.Character == firstCharacter and humanoid and humanoid.FloorMaterial ~= Enum.Material.Air, "lost footing")
end

local function checkMap(name)
    local room = world:FindFirstChild(name)
    check(room and #world:GetChildren() == 1 and gui:GetAttribute("Map") == name, `wrong room, expected {name}`)
end

local function awaitTrack(id)
    local deadline = os.clock() + 30
    while gui:GetAttribute("TrackIndex") ~= id and os.clock() < deadline do RunService.Heartbeat:Wait() end
    if gui:GetAttribute("TrackIndex") ~= id then error(`Track {id} did not load`) end
end

local function measure(key)
    local texture = if stats.MemoryTrackingEnabled then stats:GetMemoryUsageMbForTag(Enum.DeveloperMemoryTag.GraphicsTexture) else nil
    results.measuredMB[key] = {total = math.round(stats:GetTotalMemoryUsageMb()), textures = texture and math.round(texture)}
end

local function checkFrame(cue, clock, preroll)
    local clip = cue.clip
    local offset = if cue.preRoll then -preroll else 0
    local elapsed = (clock-offset-(cue.playbackOrigin or cue.time))*(cue.rate or 1)
    if cue.loop then elapsed %= clip.durationMs end
    local frame = math.clamp(math.floor(elapsed*clip.fps/1000),0,clip.frameCount-1)
    local cell = frame%(clip.cols*clip.rows)
    local image = clip.pages[1+frame//(clip.cols*clip.rows)]
    local rect = Vector2.new(cell%clip.cols*clip.frameSize[1], cell//clip.cols*clip.frameSize[2])
    local layer = if cue.composition=="background" then stage.BackgroundFilm else stage.Cinematics
    local found = 0
    for _,container in layer:GetChildren() do
        if container.Name~="Clip" or not container.Visible then continue end
        for _,page in container:GetChildren() do
            if page.Visible and page.Image==image and page.ImageRectOffset==rect and page.IsLoaded then found += 1 end
        end
    end
    check(found==1,`expected one visible frame {frame} at {clock} in {layer.Name}, found {found}`)
    if cue.composition=="background" then
        check(stage.Blackout.BackgroundTransparency>0 and stage.ScreenFade.BackgroundTransparency>0,
            `film covered by blackout at {clock}`)
    end
    results.frameSamples += 1
end

local function checkMedia(track)
    check(gui:GetAttribute("PendingMedia")==0 and not gui:GetAttribute("MediaError"), "preload incomplete")
    if track.pilot then
        check(gui:GetAttribute("IntroActive") and gui:GetAttribute("PreloadedPages")==#track.pilot.cutscene.pages, "pilot")
        local clip=track.pilot.cutscene
        results.pilotPages += #clip.pages
        for _,frame in {0,clip.cols*clip.rows,clip.frameCount-1} do
            draw("Seek",(frame+.25)*1000/clip.fps-clip.durationMs)
            check(gui:GetAttribute("CutsceneFrame")==frame+1 and gui:GetAttribute("CutscenePage")==1+frame//(clip.cols*clip.rows),
                `pilot frame {frame}`)
        end
        results.pilots += 1
    end
    local images, expectedVideos, expectedSounds, preroll = {}, 0, 0, 0
    for _,cue in track.scene.cues do
        if track.pilot and cue.preRoll then continue end
        if cue.preRoll then preroll = math.max(preroll, cue["end"] + (cue.postRoll or 0)) end
        if cue.kind=="video" then
            expectedVideos += 1
            if cue.clip and cue.clip.audio and not cue.muted then expectedSounds += 1 end
        elseif cue.kind=="sound" then
            expectedSounds += 1
        end
    end
    local videos, sounds = 0, 0
    local objects = stage.Cinematics:GetChildren()
    for _,obj in stage.BackgroundFilm:GetChildren() do table.insert(objects,obj) end
    for _,obj in objects do
        if obj:IsA("VideoFrame") then
            check(obj.IsLoaded and obj.TimeLength > 0, `unavailable video {obj.Video}`)
            videos += 1
        elseif obj:IsA("Frame") and obj.Name=="Clip" then
            videos += 1
            local pages = obj:GetChildren()
            check(#pages>0, "empty clip")
            for _,page in pages do
                check(page:IsA("ImageLabel") and page.IsLoaded, "unavailable clip page")
                results.pages += 1
            end
        elseif obj:IsA("AudioPlayer") then
            check(obj.IsReady and obj.TimeLength>0, "unavailable cue audio")
            sounds += 1
        elseif obj:IsA("ImageLabel") then
            images[obj.Image] = obj
            results.images += 1
        end
    end
    check(videos==expectedVideos and sounds==expectedSounds, "missing video or audio cue")
    results.videos += videos
    results.sounds += sounds
    for _,cue in track.scene.cues do
        if cue.kind~="video" or not cue.clip then continue end
        local offset = if cue.preRoll then -preroll else 0
        local start = cue.time+offset
        local stop = math.min(cue["end"]+offset,audio.TimeLength*1000)
        for _,fraction in {.07,.83,.35} do
            local time = start+(stop-start)*fraction
            draw("Seek",time)
            checkFrame(cue,time,preroll)
        end
        if cue.composition=="background" then
            results.background += 1
            local far = stage:FindFirstChild("Distance")
            check(far and far.CurrentCamera==stage.Room.CurrentCamera and far.ZIndex<stage.BackgroundFilm.ZIndex
                and stage.BackgroundFilm.ZIndex<stage.Room.ZIndex and stage.Room.BackgroundTransparency==1,"film depth")
            draw("Motion")
            local hidden = true
            for _,clip in stage.BackgroundFilm:GetChildren() do if clip.Visible then hidden=false end end
            check(hidden,"background motion still active")
            draw("Motion")
            checkFrame(cue,start+(stop-start)*.35,preroll)
        end
    end
    -- Hidden labels can report IsLoaded=false until the first frame that uses them.
    local seen = {}
    for _,cue in track.scene.cues do
        if cue.kind~="image" or seen[cue.path] then continue end
        seen[cue.path] = true
        local start = cue.time - (if cue.preRoll then preroll else 0)
        if start >= audio.TimeLength*1000 then
            results.beyondRecording += 1
        elseif cue.ending=="good" then
            results.otherBranch += 1
        else
            draw("Seek", start + math.min(1, (cue["end"]-cue.time)/2))
            local image = images[cue.path]
            check(image and image.Visible and image.IsLoaded, `image unavailable at {start}`)
            if image and image.Visible and image.IsLoaded then results.visibleImages += 1 end
        end
    end
end

local function checkEndings(track,id)
    local inputs = player.PlayerScripts.RehearsalControls
    local bindings = {}
    for lane=0,3 do
        local binding = Instance.new("InputBinding")
        binding.Type = Enum.InputBindingType.Scriptable
        binding.Parent = inputs[`Lane{lane+1}Key1`]
        bindings[lane] = binding
    end
    local targets = track.gameplay.gimmicks.CustardNote.targets
    for _,goal in {9,10} do
        draw("Replay")
        awaitTrack(id)
        check(gui:GetAttribute("Collected")==0 and not gui:GetAttribute("Ending"),"previous run carried into replay")
        draw("Seek",targets[1][1]-90)
        local firstHealth
        for i=1,goal do
            local time,lane=table.unpack(targets[i])
            -- Seeking through the controls resets the count, so move only the audio clock here.
            audio.TimePosition=(time-45)/1000
            RunService.PreRender:Wait()
            bindings[lane]:Fire(true)
            RunService.PreRender:Wait()
            bindings[lane]:Fire(false)
            RunService.PreRender:Wait()
            if i==1 then firstHealth=gui:GetAttribute("Health") end
            check(gui:GetAttribute("Collected")==i,`pickup {i} at {time}`)
        end
        audio.TimePosition=(track.gameplay.custard.ending-65)/1000
        local deadline=os.clock()+2
        repeat RunService.PreRender:Wait() until gui:GetAttribute("Ending") or os.clock()>deadline
        RunService.PreRender:Wait()
        local expected=if goal==10 then "good" else "bad"
        local shown=0
        for _,cue in track.scene.cues do
            if not cue.ending then continue end
            for _,art in stage.Cinematics:GetChildren() do
                if art:IsA("ImageLabel") and art.Image==cue.path and art.Visible then
                    shown+=1
                    check(cue.ending==expected and art.IsLoaded,"incorrect or unloaded ending art")
                end
            end
        end
        local outcome=gui:GetAttribute("Ending")
        check(shown==1 and outcome==expected and gui:GetAttribute("CollectedAtDecision")==goal,"wrong ending")
        table.insert(results.pickups,{count=gui:GetAttribute("Collected"),ending=outcome,visible=shown,
            firstHitHealth=firstHealth,health=gui:GetAttribute("Health"),songMs=gui:GetAttribute("SongMs")})
    end
    for _,binding in bindings do binding:Destroy() end
end

local function checkTrack(id)
    local track = HttpService:JSONDecode(library[`Track{id}`].Value)
    draw("Select", track.id)
    awaitTrack(id)
    checkMap(track.scene.room)
    check(audio.IsReady and audio.TimeLength > 0, "missing recording")
    local start = gui:GetAttribute("SongMs")
    local deadline = os.clock() + 1
    repeat RunService.PreRender:Wait() until gui:GetAttribute("SongMs") > start or os.clock() >= deadline
    check(gui:GetAttribute("SongMs") > start, "clock stalled")
    draw("Pause")
    if track.gameplay.staggerAlpha then
        for _,sample in {{119000,0,0},{131896.648,.5,.2},{134413.408,1,1}} do
            draw("Seek",sample[1])
            check(math.abs(1-stage.Lanes.Player1.ImageTransparency-sample[2])<.001
                and math.abs(1-stage.Lanes.Player4.ImageTransparency-sample[3])<.001,"interlude receptor opacity")
        end
    end
    if track.pilot or #stage.BackgroundFilm:GetChildren()>0 then measure(track.id) end
    for name,rule in track.gameplay.gimmicks or {} do
        results.specialRules += 1
        if rule.headImage then
            local uri=track.noteImages[name]
            for _,target in rule.targets do
                draw("Seek",target[1]-140)
                local visible=0
                for _,head in stage.Lanes:GetChildren() do
                    if head.Name=="Note" and head.Image==uri and head.Visible and head.IsLoaded
                        and head.ImageRectSize==Vector2.zero and head.Rotation==0
                        and math.abs(head.Size.X.Scale-.072*rule.scale)<.0001 then visible+=1 end
                end
                check(visible==1,`special head {name} missing at {target[1]}`)
            end
        end
    end
    checkMedia(track)
    draw("Seek", 0)
    local right = stage.AbsolutePosition.X
    for lane=1,4 do
        local pad = stage.Lanes[`Tap{lane}`]
        local receptor = stage.Lanes[`Player{lane}`]
        local x, width = pad.AbsolutePosition.X, pad.AbsoluteSize.X
        local center = receptor.AbsolutePosition.X + receptor.AbsoluteSize.X/2
        check(width>=44 and pad.AbsoluteSize.Y>=44 and x>=right-.5 and math.abs(x+width/2-center)<.5,
            `tap target {lane} too small, overlapping or misaligned`)
        right = x + width
    end
    check(right<=stage.AbsolutePosition.X+stage.AbsoluteSize.X+.5, "last tap target clipped")
    local previous = track.scene.room
    for _,change in track.scene.changes do
        draw("Seek", change.time)
        checkMap(change.map)
        draw("Seek", change.time - 1)
        checkMap(previous)
        previous = change.map
        results.swaps += 1
    end
    if #track.scene.changes > 0 then
        draw("Seek", audio.TimeLength*1000-300)
        draw("Pause")
        deadline = os.clock() + 2
        while not gui:GetAttribute("Finished") and os.clock() < deadline do RunService.Heartbeat:Wait() end
        check(gui:GetAttribute("Finished") and not stage.Visible and #world:GetChildren()==0,"room left after recording")
        checkGround()
        draw("Pause")
        awaitTrack(id)
        checkMap(track.scene.room)
        results.endings += 1
    end
    if track.gameplay.custard then checkEndings(track,id) end
    checkGround()
    draw("Stop")
    check(gui:GetAttribute("Stopped") and not audio.IsPlaying and not stage.Visible
        and #world:GetChildren()==0 and #stage.Cinematics:GetChildren()==0
        and #stage.BackgroundFilm:GetChildren()==0 and not stage:FindFirstChild("Distance")
        and gui:GetAttribute("Collected")==0 and not gui:GetAttribute("CollectedAtDecision")
        and not gui:GetAttribute("Ending"), "incomplete Stop")
    results.charts += 1
end

local wasStill = gui.Backdrop.Playback.Motion.Text=="Still"
if wasStill then draw("Motion") end
measure("before")
for i=1,#library:GetChildren() do checkTrack(i) end
measure("afterStop")
if wasStill then draw("Motion") end
return HttpService:JSONEncode(results)
