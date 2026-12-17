--!strict
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local HttpService = game:GetService("HttpService")
local GuiService = game:GetService("GuiService")
local TweenService = game:GetService("TweenService")
local ContentProvider = game:GetService("ContentProvider")
local SoundService = game:GetService("SoundService")

if not RunService:IsStudio() then return end
local player = Players.LocalPlayer
local library = script:WaitForChild("Rehearsal")
local maps = script:WaitForChild("StageMaps")
local dark, ink, acid = Color3.fromHex("10151D"), Color3.fromHex("F3F7FC"), Color3.fromHex("DAFF76")
local gui = Instance.new("ScreenGui")
gui.Name = "StageRehearsal"
gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
gui.ScreenInsets = Enum.ScreenInsets.DeviceSafeInsets
gui.ResetOnSpawn = false
gui.DisplayOrder = 5
gui.Parent = player:WaitForChild("PlayerGui")
local inputs = Instance.new("InputContext")
inputs.Name = "RehearsalControls"
inputs.Priority = 2100
inputs.Sink = true
inputs.Parent = player:WaitForChild("PlayerScripts")
local audio = Instance.new("AudioPlayer")
audio.Name = "RehearsalMusic"
audio.Volume = 0.55
audio.Parent = SoundService
local output = Instance.new("AudioDeviceOutput")
output.Parent = audio
local wire = Instance.new("Wire")
wire.SourceInstance, wire.TargetInstance = audio, output
wire.Parent = output

local function box(parent: Instance, name: string, z: number, color: Color3?): Frame
    local f = Instance.new("Frame")
    f.Name = name
    f.BorderSizePixel = 0
    f.BackgroundColor3 = color or dark
    f.BackgroundTransparency = if color then 0 else 1
    f.Size = UDim2.fromScale(1,1)
    f.ZIndex = z
    f.Parent = parent
    return f
end

local function picture(parent: Instance, name: string, path: string, z: number): ImageLabel
    local im = Instance.new("ImageLabel")
    im.Name = name
    im.Image = path
    im.BackgroundTransparency = 1
    im.Size = UDim2.fromScale(1,1)
    im.ZIndex = z
    im.Parent = parent
    return im
end

local function text(parent: Instance, name: string, z: number, size: number, button: boolean?): any
    local t: any = Instance.new(if button then "TextButton" else "TextLabel")
    t.Name = name
    t.Text = ""
    t.Font = Enum.Font.GothamBold
    t.BackgroundColor3 = dark
    t.TextColor3 = ink
    t.BorderSizePixel = 0
    t.TextScaled = true
    t.ZIndex = z
    t.Size = UDim2.fromScale(1,1)
    local cap = Instance.new("UITextSizeConstraint")
    cap.MaxTextSize = size
    cap.MinTextSize = 8
    cap.Parent = t
    t.Parent = parent
    return t
end

local back = box(gui,"Backdrop",1,dark)
local viewport = box(back,"Stage",2,Color3.new())
viewport.ClipsDescendants = true
viewport.AnchorPoint = Vector2.new(0.5,0.5)
local stage = Instance.new("ViewportFrame")
stage.Name = "Room"
stage.Ambient = Color3.fromRGB(196,192,187)
stage.LightColor = Color3.fromRGB(230,215,196)
stage.LightDirection = Vector3.new(-0.35,-0.7,-0.65)
stage.BackgroundColor3 = Color3.new()
stage.Size = UDim2.fromScale(1,1)
stage.Parent = viewport
local camera = Instance.new("Camera")
camera.Parent = stage
stage.CurrentCamera = camera
local world = Instance.new("WorldModel")
world.Parent = stage
local shades = box(viewport,"Blackout",3,Color3.new())
local media = box(viewport,"Cinematics",4)
local notice = text(back,"MediaStatus",9,18)
notice.Position,notice.Size = UDim2.fromScale(0.1,0.82),UDim2.fromScale(0.8,0.08)
notice.TextWrapped = true
notice.Visible = false
local flare = box(viewport,"Flash",5,ink)
local topBar, bottomBar = box(viewport,"TopBar",6,Color3.new()),box(viewport,"BottomBar",6,Color3.new())
bottomBar.AnchorPoint = Vector2.new(0,1)
bottomBar.Position = UDim2.fromScale(0,1)
local lanes = box(viewport,"Lanes",7)
lanes.AnchorPoint = Vector2.new(0.5,0.5)
local caption = text(viewport,"Caption",8,22)
caption.AnchorPoint = Vector2.new(0.5,1)
caption.Position,caption.Size = UDim2.fromScale(0.5,0.96), UDim2.fromScale(0.72,0.105)
caption.TextWrapped = true
local meter = box(back,"Health",6,Color3.fromHex("AD4968"))
local healthFill = box(meter,"Remaining",1,acid)
local title = text(back,"Title",7,16)
local score = text(back,"Score",7,15)
score.TextColor3 = acid
local controls = box(back,"Playback",8,dark)
controls.Size = UDim2.new(1,0,0,46)
controls.Position = UDim2.new(0,0,1,-46)
local heal = text(viewport,"Heal",9,16,true)
heal.Text = "Heal  [Space]"
heal.TextColor3 = acid
heal.Size = UDim2.fromOffset(124,44)
heal.Position = UDim2.fromScale(0.5,0.82)
heal.AnchorPoint = Vector2.new(0.5,1)
heal.Visible = false

local function layout()
    local w,h = back.AbsoluteSize.X,back.AbsoluteSize.Y
    local inset = if w < 700 then 53 else 10
    local header = if w < 700 then 50 else 32
    local height = math.max(1,math.min(w * 9/16,h - 46 - header - inset - 5))
    viewport.Size = UDim2.fromOffset(height * 16/9,height)
    viewport.Position = UDim2.new(0.5,0,0.5,(header + inset - 51)/2)
    title.Size = UDim2.new(if w<700 then 1 else 0.65, if w<700 then 0 else -150,0,if w<700 then 25 else 32)
    title.Position = UDim2.fromOffset(if w<700 then 0 else 150,inset)
    score.Size,score.Position = UDim2.new(if w<700 then 1 else 0.35,0,0,if w<700 then 25 else 32), UDim2.new(if w<700 then 0 else 0.65,0,0,inset + (if w<700 then 25 else 0))
    meter.Size, meter.Position = UDim2.new(1,0,0,5),UDim2.new(0,0,1,-51)
end
back:GetPropertyChangedSignal("AbsoluteSize"):Connect(layout)
layout()

local styles: any = {}
for _, style in Enum.EasingStyle:GetEnumItems() do styles[style.Name:lower()] = style end
styles.expo,styles.circ = Enum.EasingStyle.Exponential, Enum.EasingStyle.Circular
local function at(curve: {any}, ms: number, default: any): any
    local lo,hi = 0,#curve
    while lo < hi do
        local mid = math.ceil((lo+hi)/2)
        if curve[mid][1] <= ms then lo=mid else hi=mid-1 end
    end
    if lo==0 then return default end
    local key = curve[lo]
    if not key[4] or key[4]<=0 or ms>=key[1]+key[4] then return key[2] end
    local t = TweenService:GetValue((ms-key[1])/key[4],key[5],key[6])
    return key[3]+(key[2]-key[3])*t
end

local function timeline(track: any): any
    local curves: any = {}
    local function get(name: string, ms: number, default: any): any
        return if curves[name] then at(curves[name],ms,default) else default
    end
    local function add(name: string, ms: number, value: any, dur: number?, default: number?, style: string?, dir: string?)
        local curve = curves[name] or {}
        curves[name] = curve
        local ease = styles[string.lower(style or "linear")] or Enum.EasingStyle.Linear
        local direction = if dir=="Out" then Enum.EasingDirection.Out elseif dir=="In" then Enum.EasingDirection.In else Enum.EasingDirection.InOut
        -- Start interrupted moves at their current value, including when seeking backwards.
        local from = if dur and dur>0 then at(curve,ms,default or 0) else nil
        table.insert(curve,{ms,value,from,dur,ease,direction})
    end
    local lastMs,lastBeat,lastBpm = 0,0,track.bpm
    for _,change in track.tempo do
        lastBeat += (change.startTime-lastMs)*lastBpm/60000
        lastMs,lastBpm=change.startTime,change.bpm
        add("tempo",lastMs,lastBpm)
        add("beatOffset",lastMs,lastBeat-lastMs*lastBpm/60000)
    end
    for _,change in track.scene.changes do add("room",change.time,change.map) end
    for _,group in track.events do
        local ms=group[1]
        for _,event in group[2] do
            local name,a,b = event[1],event[2],event[3]
            if name=="Set Property" then add(a,ms,b)
            elseif name=="Set Camera Zoom" or name=="Set HUD Zoom" then
                add(if name=="Set HUD Zoom" then "hud" else "zoom",ms,tonumber(a) or 1,(tonumber(b) or 0)*1000,1,"sine")
            elseif name=="Codename Camera Zoom" then
                add(if a[3]=="camHUD" then "hud" else "zoom",ms,a[2],if a[1] then a[4]*15000/get("tempo",ms,track.bpm) else 0,1,a[5],a[6])
            elseif name=="Add Camera Zoom" then
                add("pulse",ms,{ms,tonumber(a) or 0.015,tonumber(b) or 0.03})
            elseif name=="Change Scroll Speed" then add("scroll",ms,tonumber(a) or 1,(tonumber(b) or 0)*1000,1)
            elseif name=="Codename Scroll Speed Change" then
                add("scroll",ms,a[2]/track.speed,if a[1] then a[3]*15000/get("tempo",ms,track.bpm) else 0,1,a[4],a[5])
            elseif name=="Codename Camera Bop" then add("bop",ms,a)
            elseif name=="Blammed Lights" then add("light",ms,tonumber(a) or 0)
            elseif name=="Afternight Bars Underlay" then add("bars",ms,a/200,b*1000)
            elseif name=="Afternight Fade Underlay" then add("fade",ms,b,a*1000)
            elseif name=="Afternight Game Fade" then add("stageFade",ms,if a then 0 else 1,b*1000)
            elseif name=="Afternight HUD Fade" then add("hudFade",ms,if a then 0 else 1,b*1000)
            elseif name=="Afternight Subtitles" then add("caption",ms,a)
            elseif name=="Afternight Flash" or name=="Afternight Flash Underlay" then
                add("flash",ms,{ms,math.max(1,a*1000),Color3.fromHex(b)})
            elseif name=="Screen Shake" then
                local values=string.split(tostring(a),",")
                add("shake",ms,{ms+(tonumber(values[1]) or 0)*1000,tonumber(values[2]) or 0})
            end
        end
    end
    for _,cue in track.camera do
        local ms,pos = cue.StrumTime,cue.Position or {}
        local duration = if cue.Easing=="Instant" or ms==0 then 0 else ((cue.Duration and cue.Duration*15000/get("tempo",ms,track.bpm)) or 190)/get("camGame.cameraSpeed",ms,1)
        local shift = if track.single or cue.Target==2 then 0 elseif cue.Target==0 then 0.082 else -0.082
        add("x",ms,shift-(pos.X or 0)/1280,duration,0,cue.Easing or "sine",cue.EasingDirection)
        add("y",ms,-(pos.Y or 0)/720,duration,0,cue.Easing or "sine",cue.EasingDirection)
    end
    track.maxHold=0
    for _,row in track.notes do
        track.maxHold=math.max(track.maxHold,row[4])
    end
    for _,rule in track.gameplay.drain or {} do add("drain",rule[1],rule) end
    for _,rule in track.gameplay.gainLimit or {} do add("gainLimit",rule[1],rule[2]) end
    for _,rule in track.gameplay.laneShake or {} do add("laneShake",rule[1],rule[2]) end
    for _,ms in track.gameplay.resetHealth or {} do add("reset",ms,ms) end
    for _,rule in track.gameplay.beatLights or {} do add("beatLights",rule[1],rule) end
    return get
end

local tracks = {}
local chartIndex: {[string]: number} = {}
for _,entry in library:GetChildren() do
    if entry:IsA("StringValue") then
        local id = tonumber(entry.Name:sub(6)) :: number
        tracks[id] = entry
        chartIndex[HttpService:JSONDecode(entry.Value).id] = id
    end
end
local index,generation,pos,preroll = 1,0,0,0
local paused,ready,finished = false,false,false
local track: any, get: any
local film: {any} = {}
local images: {[string]: ImageLabel} = {}
local markers: {any}, pool: {any}, taken: {[number]: boolean} = {},{},{}
local hitUntil: {number}, holds: {any} = {},{}
local health,hits,misses,judge,first = 1,0,0,1,1
local collected, lastReset = 0,-1
local ending: string? = nil
local reduced = GuiService.ReducedMotionEnabled
local playButton: TextButton
local currentRoom: Model? = nil
local templates: {[string]: Model} = {}
local lights: {BasePart} = {}
local pilot: any = nil

local function mediaError(message: string)
    notice.Text=message
    notice.Visible=true
    gui:SetAttribute("MediaError",message)
end

local function clearPilotIntro()
    if not pilot then return end
    pilot.active=false
    if pilot.intro then pilot.intro:Destroy() pilot.intro=nil end
    if pilot.audio then pilot.audio:Destroy() pilot.audio=nil end
    table.clear(pilot.pages)
    gui:SetAttribute("IntroActive",false)
end

local function clearPilot()
    clearPilotIntro()
    pilot=nil
    for _,name in {"CutsceneFrame","CutscenePage","PreloadedPages"} do gui:SetAttribute(name,nil) end
end

local function setupPilot(preload: {Instance}, warmup: Frame)
    local data=track.pilot
    local clip=data.cutscene
    assert(clip.version==1 and clip.fps>0 and clip.frameCount>0 and clip.cols>0 and clip.rows>0,"Invalid pilot cutscene")
    assert(#clip.pages==math.ceil(clip.frameCount/(clip.cols*clip.rows)),"Incomplete cutscene pages")
    local function resolve(path: string): string
        local uri=data.assets[path]
        assert(type(uri)=="string" and uri~="",`Missing pilot media: {path}`)
        return uri
    end
    local state: any={pages={},samples={},active=false,frame=-1}
    pilot=state
    state.intro=box(media,"PilotIntro",10,Color3.new())
    for _,path in clip.pages do
        local image=picture(state.intro,"Page",resolve(path),1)
        image.ImageRectSize=Vector2.new(clip.frameSize[1],clip.frameSize[2])
        image.Visible=false
        table.insert(state.pages,image)
        table.insert(preload,image)
        local sample=picture(warmup,"PageSample",image.Image,1)
        sample.ImageTransparency=.98
        table.insert(state.samples,sample)
    end
    local skip=text(state.intro,"Skip",2,18,true)
    skip.Text="Skip intro  [X]"
    skip.AnchorPoint=Vector2.new(1,1)
    skip.Position,skip.Size=UDim2.fromScale(.98,.98),UDim2.fromOffset(170,36)
    skip.Activated:Connect(function()
        local control=gui:FindFirstChild("Control") :: BindableEvent?
        if control then control:Fire("Forward") end
    end)
    local dialogue=Instance.new("AudioPlayer")
    state.audio=dialogue
    dialogue.Name="PilotDialogue"
    dialogue.Asset=resolve(clip.audio)
    dialogue.Volume=.48
    local device=Instance.new("AudioDeviceOutput")
    device.Parent=dialogue
    local connection=Instance.new("Wire")
    connection.SourceInstance,connection.TargetInstance=dialogue,device
    connection.Parent=device
    dialogue.Parent=SoundService
    dialogue.Ended:Connect(function() state.ended=true end)
    table.insert(preload,dialogue)
    preroll=clip.durationMs
end

local function drawPilot()
    if not pilot then return end
    if pilot.active and pilot.intro then
        local clip=track.pilot.cutscene
        local frame=math.clamp(math.floor(pilot.audio.TimePosition*clip.fps),0,clip.frameCount-1)
        if frame~=pilot.frame then
            local cell=frame%(clip.cols*clip.rows)
            local page=frame//(clip.cols*clip.rows)+1
            local image=pilot.pages[page]
            image.ImageRectOffset=Vector2.new((cell%clip.cols)*clip.frameSize[1],(cell//clip.cols)*clip.frameSize[2])
            image.Visible=true
            if not image.IsLoaded then return end
            for index,other in pilot.pages do if index~=page then other.Visible=false end end
            pilot.frame=frame
            gui:SetAttribute("CutsceneFrame",frame+1)
            gui:SetAttribute("CutscenePage",page)
        end
    end
end

local function showRoom(name: string?)
    if name == (currentRoom and currentRoom.Name) then return end
    local previous = currentRoom
    local nextRoom = if name then templates[name]:Clone() else nil
    table.clear(lights)
    if nextRoom then
        nextRoom:PivotTo(CFrame.identity)
        local scenery=nextRoom:FindFirstChild("Scenery")
        if scenery then
            for i=1,8 do
                local part=scenery:FindFirstChild(`BeatLight{i}`)
                if part and part:IsA("BasePart") then table.insert(lights,part) end
            end
        end
        nextRoom.Parent = world
    end
    currentRoom = nextRoom
    gui:SetAttribute("Map",name)
    if previous then previous:Destroy() end
end

local function finish()
    if finished then return end
    finished = true
    clearPilot()
    pos = audio.TimeLength*1000
    for _,pair in film do
        if pair[1].kind == "sound" then
            pair[2]:Stop()
            pair[2].TimePosition=0
        else
            if pair[1].kind == "video" then pair[2]:Pause() end
            pair[2].Visible = false
        end
    end
    showRoom(nil)
    viewport.Visible = false
    back.BackgroundTransparency = 1
    playButton.Text = "Replay"
    gui:SetAttribute("SongMs",math.round(pos))
    gui:SetAttribute("Finished",true)
end

local function makeNote(i: number): any
    local head = picture(lanes,"Note",track.skin,3)
    head.ImageRectSize = Vector2.new(96,96)
    head.AnchorPoint = Vector2.new(0.5,0.5)
    local trail = box(lanes,"Sustain",1,acid)
    trail.AnchorPoint = Vector2.new(0.5,0)
    pool[i] = {head,trail}
    return pool[i]
end

local function listen(lane: number, down: boolean)
    if not ready or paused or pos<0 or finished then return end
    if not down then
        if holds[lane] and pos < holds[lane]-95 then misses+=1 health=math.max(0,health-0.04) end
        holds[lane] = nil
        return
    end
    hitUntil[lane+4] = pos+95
    local best,dist = nil,146
    for i=judge,#track.notes do
        local n=track.notes[i]
        if n[1]>pos+145 then break end
        if not taken[i] and n[2]==1 and n[3]==lane and math.abs(n[1]-pos)<dist then
            best,dist=i,math.abs(n[1]-pos)
        end
    end
    if best then
        taken[best] = true
        local note=track.notes[best]
        if note[4]>0 then holds[lane]=note[1]+note[4] end
        hits+=1
        if health<=get("gainLimit",note[1],2) then health=math.min(2,health+0.03) end
        if note[5]=="CustardNote" and track.gameplay.custard and not ending then
            collected+=1
            health=math.min(2,health+track.gameplay.custard.heal)
            gui:SetAttribute("Collected",collected)
        end
    end
end

local function seek(ms: number)
    pos=math.clamp(ms,-preroll,audio.TimeLength*1000)
    audio:Stop()
    if pos>=audio.TimeLength*1000 then finish() return end
    finished=false
    gui:SetAttribute("Finished",false)
    gui:SetAttribute("SongMs",math.round(pos))
    back.BackgroundTransparency=0
    viewport.Visible=true
    showRoom(get("room",pos,track.scene.room))
    audio.TimePosition=math.max(0,pos/1000)
    if pilot then
        if pos<0 and pilot.audio then
            pilot.active=true
            pilot.ended=false
            pilot.audio.TimePosition=(pos+preroll)/1000
            drawPilot()
            if not paused then pilot.audio:Play() end
            gui:SetAttribute("IntroActive",true)
        else clearPilotIntro() end
    end
    if not paused and not finished and pos>=0 then audio:Play() end
    judge=1
    while judge<=#track.notes and track.notes[judge][1]<pos-1 do judge+=1 end
    first=judge
    hits,misses,health=0,0,1
    lastReset=get("reset",pos,-1)
    collected,ending=0,nil
    gui:SetAttribute("Collected",0)
    gui:SetAttribute("Ending",nil)
    table.clear(taken)
    table.clear(holds)
    table.clear(hitUntil)
end

local function loadTrack(id: number, start: number?)
    generation+=1
    local session=generation
    ready=false
    finished=false
    gui:SetAttribute("TrackIndex",nil)
    gui:SetAttribute("TrackName",nil)
    gui:SetAttribute("ChartKey",nil)
    gui:SetAttribute("SongMs",nil)
    gui:SetAttribute("Finished",false)
    audio:Stop()
    index=(id-1)%#tracks+1
    clearPilot()
    notice.Visible=false
    gui:SetAttribute("MediaError",nil)
    gui:SetAttribute("Stopped",false)
    local previousWarmup=back:FindFirstChild("Warmup")
    if previousWarmup then previousWarmup:Destroy() end
    track=HttpService:JSONDecode(tracks[index].Value)
    title.Text=`{track.pack}  /  {track.name}  ({track.difficulty})`
    score.Text="Loading recording..."
    showRoom(nil)
    table.clear(templates)
    media:ClearAllChildren()
    table.clear(film)
    table.clear(images)
    back.BackgroundTransparency=0
    for _,pair in pool do pair[1].Visible=false pair[2].Visible=false pair[1].Image=track.skin end
    for _,m in markers do m.Image=track.skin end
    for lane=1,4 do
        local pad=lanes:FindFirstChild("Tap"..lane) :: TextButton
        local x=if track.single then 0.362 else 0.637
        pad.Position=UDim2.fromScale(x+(lane-1)*0.092,0)
    end
    viewport.Visible=false
    audio.Asset=track.audio
    local preload: {Instance}={audio,markers[1]}
    local names = {track.scene.room}
    for _,change in track.scene.changes do table.insert(names,change.map) end
    for _,name in names do
        if templates[name] then continue end
        local template = maps:FindFirstChild(name)
        if not template or not template:IsA("Model") or not template.PrimaryPart then
            score.Text=`Missing stage {name}`
            return
        end
        templates[name] = template
        table.insert(preload,template)
    end
    local warmup=box(back,"Warmup",1)
    warmup.Size=UDim2.fromOffset(3,3)
    warmup.Position=UDim2.fromScale(.5,.5)
    preroll=0
    for _,cue in track.scene.cues do
        if track.pilot and cue.preRoll then continue end
        local obj: any
        if cue.kind=="sound" then
            obj=Instance.new("AudioPlayer")
            obj.Name="EventSound"
            obj.Asset=cue.path
            obj.Looping=cue.loop==true
            obj.Volume=if cue.muted then 0 else (cue.volume or 1)
            obj.PlaybackSpeed=cue.rate or 1
            obj.Parent=media
            local cueWire=Instance.new("Wire")
            cueWire.SourceInstance=obj
            cueWire.TargetInstance=output
            cueWire.Parent=obj
            table.insert(preload,obj)
        elseif cue.kind=="video" then
            obj=Instance.new("VideoFrame")
            obj.Name="Clip"
            obj.Video=cue.path
            obj.Looped=cue.loop==true
            obj.Volume=if cue.preRoll then 0.48 else 0
            obj.Size=UDim2.fromScale(1,1)
            obj.BackgroundTransparency=1
            obj.Parent=media
            table.insert(preload,obj)
        else
            obj=images[cue.path]
            if not obj then
                obj=picture(media,"Art",cue.path,3)
                images[cue.path]=obj
                obj.ScaleType=if cue.stretch then Enum.ScaleType.Stretch else Enum.ScaleType.Fit
                obj.AnchorPoint=Vector2.new(0.5,0.5)
                local rect=cue.rect or {0,0,1,1}
                obj.Position=UDim2.fromScale(rect[1]+rect[3]/2,rect[2]+rect[4]/2)
                obj.Size=UDim2.fromScale(rect[3],rect[4])
                if cue.sheet then obj.ImageRectSize=Vector2.new(cue.sheet[1],cue.sheet[2]) end
                table.insert(preload,obj)
                -- Invisible labels can stay undecoded until their first 50 ms cue.
                local sample=picture(warmup,"Sample",cue.path,1)
                sample.ImageTransparency=.98
            end
        end
        if cue.kind~="sound" then obj.Visible=false end
        if cue.preRoll then preroll=math.max(preroll,cue["end"]-cue.time) end
        table.insert(film,{cue,obj})
    end
    if track.pilot then
        local valid,problem=pcall(setupPilot,preload,warmup)
        if not valid then
            clearPilot()
            preroll=0
            mediaError(`Pilot media unavailable: {problem}`)
            warmup:Destroy()
            return
        end
    end
    get=timeline(track)
    local failed=0
    local ok,err=pcall(function()
        ContentProvider:PreloadAsync(preload,function(_,status)
            if status~=Enum.AssetFetchStatus.Success then failed+=1 end
        end)
    end)
    local deadline=os.clock()+(if pilot then 5 else 1)
    local missing=0
    repeat
        missing=0
        for _,sample in warmup:GetChildren() do
            if sample:IsA("ImageLabel") and not sample.IsLoaded then missing+=1 end
        end
        if generation~=session or missing==0 then break end
        RunService.PreRender:Wait()
    until os.clock()>=deadline
    local preloadedPages=0
    if generation==session and pilot then
        for _,sample in pilot.samples do if sample.IsLoaded then preloadedPages+=1 end end
    end
    warmup:Destroy()
    if generation~=session then return end
    if not ok then warn(err) mediaError("Some media could not load. Playback may be incomplete.") end
    local readyBy=os.clock()+2
    while not audio.IsReady and os.clock()<readyBy do
        RunService.PreRender:Wait()
        if generation~=session then return end
    end
    if not audio.IsReady then
        clearPilotIntro()
        mediaError("Song audio could not load. Select another song or replay.")
        return
    end
    if pilot then
        gui:SetAttribute("PreloadedPages",preloadedPages)
        table.clear(pilot.samples)
        if preloadedPages~=#track.pilot.cutscene.pages or not pilot.audio.IsReady then
            clearPilotIntro()
            preroll=0
            mediaError("Intro media could not load. Starting the song.")
        elseif failed>0 or missing>0 then
            mediaError("Some media could not load. Playback may be incomplete.")
        end
    elseif failed>0 or missing>0 then
        mediaError("Some media could not load. Playback may be incomplete.")
    end
    for _,pair in film do
        if pair[1].kind=="video" and not pair[2].IsLoaded then missing+=1 end
        if pair[1].kind=="sound" and not pair[2].IsReady then missing+=1 end
    end
    gui:SetAttribute("PendingMedia",missing)
    if pilot and pilot.audio then
        viewport.Visible=true
        pilot.pages[1].Visible=true
        local firstPage=pilot.pages[1]
        local pageDeadline=os.clock()+2
        while not firstPage.IsLoaded and os.clock()<pageDeadline do
            RunService.PreRender:Wait()
            if generation~=session then return end
        end
        if not firstPage.IsLoaded then
            clearPilotIntro()
            preroll=0
            mediaError("Intro media could not load. Starting the song.")
        end
    end
    paused=false
    viewport.Visible=true
    ready=true
    seek(start or -preroll)
    gui:SetAttribute("TrackIndex",index)
    gui:SetAttribute("TrackName",track.name)
    gui:SetAttribute("ChartKey",track.id)
end

local function tickNotes(ms: number, bpm: number)
    local reset=get("reset",ms,-1)
    if reset>lastReset then health=1 lastReset=reset end
    local target=track.gameplay.custard
    if target and not ending and ms>=target.ending then
        ending=if collected==target.goal then "good" else "bad"
        if ending=="bad" then health=.01 end
        gui:SetAttribute("Ending",ending)
    end
    while judge<=#track.notes do
        local n=track.notes[judge]
        if n[1]>ms-145 then break end
        if n[2]==1 and not taken[judge] then
            misses+=1
            health=math.max(0,health-0.04)
        end
        judge+=1
    end
    while first<=#track.notes do
        local n=track.notes[first]
        if n[1]>ms then break end
        if n[2]==0 then
            hitUntil[n[3]]=n[1]+math.max(n[4],110)
            local drain=get("drain",n[1],nil)
            if drain and health>drain[3] and n[5]~="No Animation" then health=math.max(0,health-drain[2]) end
        end
        first+=1
    end
    local positions={}
    local wave=track.gameplay.laneWave
    local y=if wave then 0 else get("camGame.y",ms,0)/720
    local speed=track.speed*get("scroll",ms,1)*0.45/720
    local width=0.072
    local jitter=if reduced then 0 else get("laneShake",ms,0)
    local hideLeft=track.single or track.gameplay.hideOpponent
    for lane=0,7 do
        local receiver=markers[lane+1]
        local x=0.087+lane%4*0.092+math.floor(lane/4)*0.55
        if track.single then x=0.362+lane%4*0.092 end
        local off=0
        if wave and ms>=wave[1] and ms<wave[2] and not reduced then
            off=wave[3]*math.cos((ms/900*bpm/50+lane*wave[4])*math.pi)/720
        end
        local base=0.135+off+(if reduced then 0 else y)
        if lane>=4 and jitter>0 then
            x+=math.noise(math.floor(ms/32)*.33,lane+0.25)*jitter/1280
            base+=math.noise(math.floor(ms/32)*.33,lane+0.75)*jitter/720
        end
        positions[lane]={x,base}
        receiver.Visible=not hideLeft or lane>=4
        receiver.Position=UDim2.fromScale(x,base)
        local lit=(hitUntil[lane] or -math.huge)>ms or (holds[lane-4] or 0)>math.max(0,ms)
        receiver.ImageRectOffset=Vector2.new((lane%4)*96,if lit then 96 else 0)
        local scale=if lit and not reduced then 1.13 else 1
        receiver.Size=UDim2.fromScale(width*scale,width*scale*16/9)
    end
    local active=0
    local begin=math.min(judge,first)
    while begin>1 and track.notes[begin-1][1]>=ms-track.maxHold do begin-=1 end
    for i=begin,#track.notes do
        local note=track.notes[i]
        local delta=note[1]-ms
        if delta*speed>1 then break end
        if (hideLeft and note[2]==0) or delta+note[4]<-150 then continue end
        local lane=note[2]*4+note[3]
        local p=positions[lane]
        local top=p[2]+math.max(0,delta*speed)
        active+=1
        local pair=pool[active] or makeNote(active)
        local head,tail=pair[1],pair[2]
        local special=track.custardSkin and note[5]=="CustardNote"
        head.Image=if special then track.custardSkin else track.skin
        head.Visible=not taken[i] and delta>=0
        local size=if special then width*.7 else width
        head.Size=UDim2.fromScale(size,size*16/9)
        head.Position=UDim2.fromScale(p[1],top)
        head.ImageRectOffset=Vector2.new(note[3]*96,96)
        tail.Visible=note[4]>0 and delta+note[4]>0
        if tail.Visible then
            tail.BackgroundColor3=if note[2]==0 then ink else acid
            tail.Position=UDim2.fromScale(p[1],top)
            tail.Size=UDim2.fromScale(0.011,(note[4]+math.min(delta,0))*speed)
        end
    end
    for i=active+1,#pool do pool[i][1].Visible=false pool[i][2].Visible=false end
end

local function drawMedia(ms: number)
    for _,image in images do image.Visible=false end
    for _,pair in film do
        local cue,obj=pair[1],pair[2]
        local start=if cue.preRoll then -preroll else cue.time
        local stop=if cue.preRoll then 0 else cue["end"]
        local active=ms>=start and ms<stop and (not cue.ending or cue.ending==ending) and not (reduced and cue.motion)
        if cue.kind=="sound" then
            local time=math.max(0,(ms-start)/1000*(cue.rate or 1))
            if active and obj.IsReady and obj.TimeLength>0 and (cue.loop or time<obj.TimeLength) then
                if cue.loop then time%=obj.TimeLength end
                if math.abs(obj.TimePosition-time)>.16 then obj.TimePosition=time end
                if paused then
                    if obj.IsPlaying then obj:Stop() end
                elseif not obj.IsPlaying then obj:Play() end
            else
                if obj.IsPlaying then obj:Stop() end
                obj.TimePosition=0
            end
        elseif cue.kind=="video" then
            obj.Visible=active and obj.IsLoaded
            if obj.Visible and obj.TimeLength>0 then
                local time=(ms-start)/1000*(cue.rate or 1)
                if cue.loop then time%=obj.TimeLength end
                if time>=obj.TimeLength then
                    obj:Pause()
                    obj.Visible=false
                    continue
                end
                if math.abs(obj.TimePosition-time)>0.13 or paused then obj.TimePosition=time end
                if paused then obj:Pause() elseif not obj.Playing then obj:Play() end
            elseif obj.Playing then obj:Pause() end
        elseif active then
            obj.Visible=true
            local elapsed=ms-start
            local opacity=cue.opacity or 1
            if cue.fadeIn then opacity*=math.min(1,elapsed/cue.fadeIn) end
            if cue.fadeOut then opacity*=math.min(1,(stop-ms)/cue.fadeOut) end
            if cue.sheet then
                local w,h,cols,count=table.unpack(cue.sheet)
                local frame=cue.frame or (if reduced then 0 else math.floor(elapsed*cue.fps/1000))
                frame=if cue.loop then frame%count else math.min(frame,count-1)
                obj.ImageRectOffset=Vector2.new((frame%cols)*w,(frame//cols)*h)
            end
            if cue.titleCard then
                local scale=if reduced then 0.5 else 0.44+0.12*elapsed/(stop-start)
                obj.Size=UDim2.fromScale(scale,scale)
                opacity*=math.min(1,elapsed/1000,(stop-ms)/1000)
            elseif cue.zoomMs then
                local scale=if reduced then 1 else 1+math.min(1,elapsed/cue.zoomMs)
                obj.Size=UDim2.fromScale(scale,scale)
            end
            obj.ImageTransparency=1-opacity
        end
    end
end

local lightColors={Color3.fromHex("00F7FF"),Color3.fromHex("00FF22"),Color3.fromHex("FF00F7"),Color3.fromHex("FF1313"),Color3.fromHex("FBFF00")}
local function draw(ms: number)
    showRoom(get("room",ms,track.scene.room))
    local bpm=get("tempo",ms,track.bpm)
    local pulse=get("pulse",ms,nil)
    local strength=if pulse and not reduced then math.exp((pulse[1]-ms)/160) else 0
    local beat=ms*bpm/60000+get("beatOffset",ms,0)
    local bop=get("bop",ms,nil)
    local kick=if bop and not reduced then math.exp(-(beat%bop[1])*60000/bpm/160)*(bop[2] or 1) else 0
    local zoom=if reduced then 1 else math.clamp(get("zoom",ms,1)+kick*.015+(if pulse then pulse[2]*strength else 0),0.65,2.5)
    local x,y=if reduced then 0 else get("x",ms,0),if reduced then 0 else get("y",ms,0)
    if not reduced then
        x+=get("camGame.x",ms,0)/1280
        y+=get("camGame.y",ms,0)/720
    end
    local shake=get("shake",ms,nil)
    if not reduced and shake and shake[1]>ms then x+=math.sin(ms*0.135)*shake[2] y+=math.sin(ms*0.091)*shake[2] end
    local roll=if reduced then 0 else get("camGame.angle",ms,0)
    drawPilot()
    camera.FieldOfView=math.clamp(35/zoom,20,43)
    camera.CFrame=CFrame.lookAt(Vector3.new(-x*14,5.8+y*4,22),Vector3.new(-x*33,3.95+y*13,0))*CFrame.Angles(0,0,math.rad(roll))
    local light=get("light",ms,0)
    stage.ImageColor3=if reduced or light<=0 then Color3.new(1,1,1) else lightColors[(light-1)%#lightColors+1]
    local pattern=get("beatLights",ms,nil)
    if pattern then
        local mode=pattern[2]
        local index=math.floor(beat)-pattern[3]
        for i,part in lights do
            local active=mode==0 or (mode==1 and index%8==i-1) or (mode==2 and (index+i)%2==0) or (mode==3 and index%2==0)
            part.Transparency=if active and not reduced then .8*(1-math.exp(-(beat%1)*5)) else .8
        end
    end
    local hud=if reduced then 1 else math.clamp(get("hud",ms,1)+kick*.03+(if pulse then pulse[3]*strength else 0),0.65,1.5)
    lanes.Position=UDim2.fromScale(0.5+(if reduced then 0 else get("camHUD.x",ms,0)/1280),0.5)
    lanes.Size=UDim2.fromScale(hud,hud)
    lanes.Rotation=if reduced then 0 else get("camHUD.angle",ms,0)
    lanes.Visible=ms>=0 and get("hudFade",ms,0)<0.95
    shades.BackgroundTransparency=1-math.max(get("fade",ms,0),get("stageFade",ms,0))
    local bars=get("bars",ms,0)
    topBar.Size,bottomBar.Size=UDim2.fromScale(1,bars),UDim2.fromScale(1,bars)
    local flash=get("flash",ms,nil)
    flare.BackgroundColor3=if flash then flash[3] else ink
    local alpha=if flash then math.max(0,1-(ms-flash[1])/flash[2]) else 0
    if track.gameplay.lightPulse then alpha=math.max(alpha*0.5,0.08*strength) end
    flare.BackgroundTransparency=if reduced then 1 else 1-alpha
    caption.Text=get("caption",ms,"")
    caption.Visible=caption.Text~=""
    tickNotes(ms,bpm)
    drawMedia(ms)
    heal.Visible=track.gameplay.spaceHeal~=nil and ms>=0
    healthFill.Size=UDim2.fromScale(health/2,1)
    local s=math.floor(math.abs(ms)/1000)
    local stamp=string.format("%s%d:%02d",if ms<0 then "Intro " else "",s//60,s%60)
    local hitLabel=if hits==1 then "hit" else "hits"
    local missLabel=if misses==1 then "miss" else "misses"
    score.Text=`{stamp}   {hits} {hitLabel}   {misses} {missLabel}`
    if track.gameplay.custard then score.Text..=`   {collected}/{track.gameplay.custard.goal} custards` end
    playButton.Text=if finished then "Replay" elseif paused then "Play" else "Pause"
    gui:SetAttribute("Health",health)
    gui:SetAttribute("SongMs",math.round(ms))
end

local function bind(name: string, keys: {Enum.KeyCode}, fn: ()->(), button: GuiButton?, release: (()->())?)
    local action=Instance.new("InputAction")
    action.Name=name
    action.Type=Enum.InputActionType.Bool
    for _,key in keys do
        local input=Instance.new("InputBinding")
        input.KeyCode=key
        input.Parent=action
    end
    if button then
        local touch=Instance.new("InputBinding")
        touch.UIButton=button
        touch.Parent=action
    end
    action.Pressed:Connect(fn)
    if release then action.Released:Connect(release) end
    action.Parent=inputs
end

local key=Enum.KeyCode
for i,keys in {{key.D,key.Left,key.DPadLeft},{key.F,key.Down,key.DPadDown},{key.J,key.Up,key.DPadUp},{key.K,key.Right,key.DPadRight}} do
    local marker=picture(lanes,"Receiver"..i,"",2)
    marker.AnchorPoint=Vector2.new(0.5,0.5)
    marker.ImageRectSize=Vector2.new(96,96)
    table.insert(markers,marker)
    local pad=text(lanes,"Tap"..i,4,14,true)
    pad.BackgroundTransparency=1
    pad.AnchorPoint=Vector2.new(0.5,0)
    pad.Size=UDim2.fromScale(0.091,1)
    pad.Position=UDim2.fromScale(0.637+(i-1)*0.092,0)
    bind("Lane"..i,keys,function() listen(i-1,true) end,pad,function() listen(i-1,false) end)
end
for i=1,4 do
    local m=markers[i]:Clone()
    m.Name="Player"..i
    m.Parent=lanes
    table.insert(markers,m)
end
bind("Recover",{key.Space,key.ButtonY},function()
    if ready and not paused and not finished and pos>=0 and track.gameplay.spaceHeal then
        health=math.min(2,health+track.gameplay.spaceHeal)
    end
end,heal)

local function command(action: string, value: (number | string)?)
    if action=="Replay" or (action=="Pause" and finished and not ready) then loadTrack(index) return end
    if action=="Stop" then
        generation+=1
        ready,finished,paused=false,true,false
        audio:Stop()
        audio.TimePosition=0
        clearPilot()
        media:ClearAllChildren()
        table.clear(film)
        table.clear(images)
        local warmup=back:FindFirstChild("Warmup")
        if warmup then warmup:Destroy() end
        showRoom(nil)
        viewport.Visible=false
        notice.Visible=false
        score.Text="Stopped"
        playButton.Text="Replay"
        gui:SetAttribute("Stopped",true)
        gui:SetAttribute("Finished",true)
        gui:SetAttribute("Map",nil)
        gui:SetAttribute("SongMs",0)
        return
    end
    if action=="Select" and value then
        local id=if type(value)=="string" then chartIndex[value] else value
        if id and tracks[id] then loadTrack(id) end
        return
    end
    if action=="Next" or action=="Prev" then loadTrack(index+(if action=="Next" then 1 else -1)) return end
    if action=="Pack" then
        local goal=index
        repeat goal=goal%#tracks+1 until goal==index or HttpService:JSONDecode(tracks[goal].Value).pack~=track.pack
        loadTrack(goal)
        return
    end
    if not ready then return end
    if action=="Pause" then
        if finished then
            if track.pilot then loadTrack(index) else paused=false seek(-preroll) end
            return
        end
        paused=not paused
        local playing=if pilot and pilot.active then pilot.audio else audio
        if paused then playing:Stop() elseif (pilot and pilot.active) or pos>=0 then playing:Play() end
    elseif action=="Seek" and type(value)=="number" then seek(value)
    elseif action=="Back" then seek(math.max(0,pos-10000))
    elseif action=="Forward" then seek(if pos<0 then 0 else pos+10000)
    elseif action=="Motion" then reduced=not reduced end
end

local labels={"Pack","Prev","Next","-10 s","Pause","+10 s / Skip","Replay","Stop","Motion"}
local actions={"Pack","Prev","Next","Back","Pause","Forward","Replay","Stop","Motion"}
local shortcuts={{key.M,key.ButtonX},{key.Q,key.ButtonL1},{key.E,key.ButtonR1},{key.Z,key.ButtonL2},{key.P,key.ButtonB},{key.X,key.ButtonR2},{},{},{key.R,key.ButtonL3}}
for i,action in actions do
    local b=text(controls,action,1,14,true)
    b.Text=labels[i]
    b.Size=UDim2.new(1/#actions,-1,1,0)
    b.Position=UDim2.fromScale((i-1)/#actions,0)
    b.BackgroundColor3=Color3.fromHex("1D2633")
    if action=="Pause" then playButton=b b.BackgroundColor3=acid b.TextColor3=dark end
    if action=="Motion" then b.Text=if reduced then "Still" else "Motion" end
    local function run()
        command(action)
        if action=="Motion" then b.Text=if reduced then "Still" else "Motion" end
    end
    b.Activated:Connect(run)
    bind(action,shortcuts[i],run)
end
local bus=Instance.new("BindableEvent")
bus.Name="Control"
bus.Event:Connect(command)
bus.Parent=gui
audio.Ended:Connect(function()
    if ready and not paused and pos>=0 and not audio.IsPlaying then finish() end
end)
local renderer=RunService.PreRender:Connect(function(dt)
    if not ready or finished then return end
    if not paused then
        if pilot and pilot.active then
            local elapsed=pilot.audio.TimePosition*1000
            local clip=track.pilot.cutscene
            if pilot.ended or elapsed>=clip.durationMs or math.floor(elapsed*clip.fps/1000)>=clip.frameCount then
                seek(0)
            else pos=elapsed-clip.durationMs end
        elseif pos<0 then
            pos=math.min(0,pos+dt*1000)
            if pos==0 then audio:Play() end
        else pos=audio.TimePosition*1000 end
    end
    draw(pos)
end)
gui.Destroying:Connect(function()
    generation+=1
    ready=false
    renderer:Disconnect()
    inputs:Destroy()
    clearPilot()
    audio:Destroy()
end)
local startChart=script:WaitForChild("StartChart") :: StringValue
loadTrack(chartIndex[startChart.Value] or 1)
