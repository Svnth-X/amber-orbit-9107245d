--!strict
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local HttpService = game:GetService("HttpService")
local GuiService = game:GetService("GuiService")
local TweenService = game:GetService("TweenService")
local ContentProvider = game:GetService("ContentProvider")
local SoundService = game:GetService("SoundService")
local UserInputService = game:GetService("UserInputService")

if not RunService:IsStudio() then return end
local player = Players.LocalPlayer
local library = script:WaitForChild("Rehearsal")
local maps = script:WaitForChild("StageMaps")
local lookModule = script:FindFirstChild("StageLook")
local StageLook = if lookModule and lookModule:IsA("ModuleScript") then require(lookModule) else nil
local dark, ink, acid = Color3.fromHex("10151D"), Color3.fromHex("F3F7FC"), Color3.fromHex("DAFF76")
local gui = Instance.new("ScreenGui")
gui.Name = "StageRehearsal"
gui:SetAttribute("Version","1.7.0")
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
stage.BackgroundColor3 = Color3.new()
stage.Size = UDim2.fromScale(1,1)
stage.ZIndex = 2
stage.Parent = viewport
local camera = Instance.new("Camera")
camera.Parent = stage
stage.CurrentCamera = camera
local world = Instance.new("WorldModel")
world.Parent = stage
local backFilm = box(viewport,"BackgroundFilm",1)
local distance: ViewportFrame? = nil
local shades = box(viewport,"Blackout",3,Color3.new())
local screenFade = box(viewport,"ScreenFade",11,Color3.new())
screenFade.BackgroundTransparency=1
local media = box(viewport,"Cinematics",4)
local notice = text(back,"MediaStatus",9,18)
notice.Position,notice.Size = UDim2.fromScale(0.1,0.82),UDim2.fromScale(0.8,0.08)
notice.TextWrapped = true
notice.Visible = false
local underFlash = box(viewport,"UnderlayFlash",5,ink)
local flare = box(viewport,"Flash",10,ink)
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
local buttons: {TextButton} = {}
local pads: {TextButton} = {}
local heal = text(viewport,"Heal",9,16,true)
heal.Text = "Heal  [Space]"
heal.TextColor3 = acid
heal.Size = UDim2.fromOffset(124,44)
heal.Position = UDim2.fromScale(0.5,0.82)
heal.AnchorPoint = Vector2.new(0.5,1)
heal.Visible = false

local function layout()
    local w,h = back.AbsoluteSize.X,back.AbsoluteSize.Y
    local columns = if w>=9*64 then 9 elseif w>=6*56 then 6 else 3
    local footer = math.ceil(#buttons/columns)*48
    controls.Size = UDim2.new(1,0,0,footer)
    controls.Position = UDim2.new(0,0,1,-footer)
    for i,button in buttons do
        local row = (i-1)//columns
        local count = math.min(columns,#buttons-row*columns)
        button.Size = UDim2.new(1/count,-4,0,44)
        button.Position = UDim2.new(((i-1)%columns)/count,2,0,row*48+2)
    end
    local inset = if w < 700 then 53 else 10
    local header = if w < 700 then 50 else 32
    local height = math.max(1,math.floor(math.min(w * 9/16,h - footer - header - inset - 7)))
    viewport.Size = UDim2.fromOffset(height * 16/9,height)
    viewport.Position = UDim2.new(0.5,0,0.5,math.floor((header + inset - footer - 5)/2))
    title.Size = UDim2.new(if w<700 then 1 else 0.65, if w<700 then 0 else -150,0,if w<700 then 25 else 32)
    title.Position = UDim2.fromOffset(if w<700 then 0 else 150,inset)
    score.Size,score.Position = UDim2.new(if w<700 then 1 else 0.35,0,0,if w<700 then 25 else 32), UDim2.new(if w<700 then 0 else 0.65,0,0,inset + (if w<700 then 25 else 0))
    meter.Size, meter.Position = UDim2.new(1,0,0,5),UDim2.new(0,0,1,-footer-5)
    notice.Position = UDim2.new(.1,0,.92,-footer-5)
end

local styles: any = {}
for _, style in Enum.EasingStyle:GetEnumItems() do styles[style.Name:lower()] = style end
styles.expo,styles.circ = Enum.EasingStyle.Exponential, Enum.EasingStyle.Circular
styles.cube = Enum.EasingStyle.Cubic
local function keyIndex(curve: {any}, ms: number): number
    local lo,hi = 0,#curve
    while lo < hi do
        local mid = math.ceil((lo+hi)/2)
        if curve[mid][1] <= ms then lo=mid else hi=mid-1 end
    end
    return lo
end

local function musicBeat(clock: {any}?, ms: number, bpm: number, offset: number): (number, number?)
    local i = if clock then keyIndex(clock,ms) else 0
    if not clock or i==0 then return ms*bpm/60000+offset,nil end
    local current,following = clock[i],clock[i+1]
    -- Interpolate between the same rounded section times used by the event cues.
    local stepsPerMs = if following then (following[2]-current[2])/(following[1]-current[1]) else bpm/15000
    return (current[2]+(ms-current[1])*stepsPerMs)/4,i-1
end

local function at(curve: {any}, ms: number, default: any): any
    local lo=keyIndex(curve,ms)
    if lo==0 then return default end
    local key = curve[lo]
    if not key[4] or key[4]<=0 then return key[2] end
    if ms>=key[1]+key[4] then
        if not key[7] then return key[2] end
        return key[7]+(key[2]-key[7])*math.exp((key[1]+key[4]-ms)/160)
    end
    local t = TweenService:GetValue((ms-key[1])/key[4],key[5],key[6])
    return key[3]+(key[2]-key[3])*t
end

local function renderedZoom(get: any, ms: number): (number, number, boolean)
    local base,hud=get("zoom",ms,1),get("hud",ms,1)
    local move=get("rendered",ms,nil)
    if not move then return base,hud,false end
    if move.op=="intro" then
        local leg=move.secondsPerLeg*1000
        local t=(ms-move.time)/leg
        if t>=2 then return base,hud,false end
        local start=if t<=1 then move.start else get("zoom",move.time+leg,1)
        local weight=TweenService:GetValue(if t<=1 then t else 2-t,Enum.EasingStyle.Cubic,Enum.EasingDirection.InOut)
        return start+(move.target-start)*weight,hud,false
    end
    local duration=move.seconds*1000
    local stop=math.min(move.time+duration,move.cancelAt or math.huge)
    local t=(math.min(stop,ms)-move.time)/duration
    local weight=1-(1-t)^3
    local gameZoom=move.from+(move.target-move.from)*weight
    local hudZoom=move.fromHud+move.hudDelta*weight
    if ms<stop then return gameZoom,hudZoom,move.suspendBop end
    -- The same return as a camera pulse, sampled from song time to support backward seeks.
    local decay=math.exp((stop-ms)/160)
    return base+(gameZoom-base)*decay,hud+(hudZoom-hud)*decay,false
end

local function timeline(track: any): any
    local curves: any = {}
    local function get(name: string, ms: number, default: any): any
        return if curves[name] then at(curves[name],ms,default) else default
    end
    local function add(name: string, ms: number, value: any, dur: number?, default: number?, style: string?, dir: string?, final: number?)
        local curve = curves[name] or {}
        curves[name] = curve
        local ease = styles[string.lower(style or "linear")] or Enum.EasingStyle.Linear
        local direction = if dir=="Out" then Enum.EasingDirection.Out elseif dir=="In" then Enum.EasingDirection.In else Enum.EasingDirection.InOut
        -- Start interrupted moves at their current value, including when seeking backwards.
        local from = if dur and dur>0 then at(curve,ms,default or 0) else nil
        table.insert(curve,{ms,value,from,dur,ease,direction,final})
    end
    local lastMs,lastBeat,lastBpm = 0,0,track.bpm
    for _,change in track.tempo do
        lastBeat += (change.startTime-lastMs)*lastBpm/60000
        lastMs,lastBpm=change.startTime,change.bpm
        add("tempo",lastMs,lastBpm)
        add("beatOffset",lastMs,lastBeat-lastMs*lastBpm/60000)
    end
    local previousMap=track.scene.room
    for i,change in track.scene.changes do
        add("room",change.time,change.map)
        if StageLook then add("transition",change.time,StageLook.transition(previousMap,track.scene.changes,i)) end
        previousMap=change.map
    end
    local zoomPlan=track.gameplay.renderedZoom or {}
    local midnight=zoomPlan[1] and zoomPlan[1].op=="intro"
    if midnight then add("fade",0,1) end
    for _,group in track.events do
        local ms=group[1]
        for _,event in group[2] do
            local name,a,b = event[1],event[2],event[3]
            if name=="Set Property" then
                -- Both spellings write the same stage roll. Later writes win, including resets.
                add(if a=="camGame.offset.rotation.z" then "camGame.angle" else a,ms,b)
            elseif name=="Set Camera Zoom" or name=="Set HUD Zoom" then
                add(if name=="Set HUD Zoom" then "hud" else "zoom",ms,tonumber(a) or 1,(tonumber(b) or 0)*1000,1,"sine")
            elseif name=="Codename Camera Zoom" then
                add(if a[3]=="camHUD" then "hud" else "zoom",ms,a[2],if a[1] then a[4]*15000/get("tempo",ms,track.bpm) else 0,1,a[5],a[6],a[9])
            elseif name=="Add Camera Zoom" then
                add("pulse",ms,{ms,tonumber(a) or 0.015,tonumber(b) or 0.03})
            elseif name=="Change Scroll Speed" then add("scroll",ms,tonumber(a) or 1,(tonumber(b) or 0)*1000,1)
            elseif name=="Codename Scroll Speed Change" then
                add("scroll",ms,a[2]/track.speed,if a[1] then a[3]*15000/get("tempo",ms,track.bpm) else 0,1,a[4],a[5])
            elseif name=="Codename Camera Bop" then add("bop",ms,a)
            elseif name=="Blammed Lights" then add("light",ms,tonumber(a) or 0)
            elseif name=="Afternight Bars Underlay" then add("bars",ms,a/200,b*1000)
            elseif name=="Afternight Fade Underlay" then add("fade",ms,b,a*1000,0,if midnight and ms==0 then "sine" else nil)
            elseif name=="Afternight Fade" then add("screenFade",ms,b,a*1000,if ms==0 and b==0 then 1 else 0)
            elseif name=="Afternight Game Fade" then add("stageFade",ms,if a then 0 else 1,b*1000)
            elseif name=="Afternight HUD Fade" or name=="Afternight HUD Alpha" then
                local alpha=if name=="Afternight HUD Alpha" then a elseif a then 1 else 0
                add("widgetAlpha",ms,alpha,b*1000,1,"quad",if track.gameplay.hudAlpha then "In" else "InOut")
            elseif name=="Afternight Game Alpha" then
                add("laneAlpha",ms,a,b*1000,1,"quad","InOut")
            elseif name=="Afternight Subtitles" then add("caption",ms,a)
            elseif name=="Afternight Flash" or name=="Afternight Flash Reverse"
                or name=="Afternight Flash Underlay" or name=="Afternight Flash Underlay Reverse" then
                local channel=if string.find(name,"Underlay") then "underFlash" else "flash"
                add(channel,ms,{ms,math.max(1,a*1000),Color3.fromHex(b),string.find(name,"Reverse")~=nil})
            elseif name=="Screen Shake" then
                local values=string.split(tostring(a),",")
                add("shake",ms,{ms+(tonumber(values[1]) or 0)*1000,tonumber(values[2]) or 0})
            end
        end
    end
    for _,cue in zoomPlan do
        if cue.op=="intro" then
            add("rendered",cue.time,cue)
        elseif cue.op=="testZoom" then
            local move=table.clone(cue)
            move.from,move.fromHud=renderedZoom(get,cue.time)
            add("rendered",cue.time,move)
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
    track.stacked={}
    track.holdChecks={}
    local checks=track.gameplay.psychHoldChecks
    local holdIndex=0
    local previous: {[number]: number}={}
    for i,row in track.notes do
        track.maxHold=math.max(track.maxHold,row[4])
        if row[2]~=1 then continue end
        if checks and row[4]>0 then
            holdIndex+=1
            track.holdChecks[row]=checks[holdIndex]
        end
        local lane=row[3]
        local j=previous[lane]
        if j and track.notes[j][1]==row[1] and track.notes[j][5]==row[5] then
            -- One physical press covers the stack. Keep its longest tail.
            if track.notes[j][4]>=row[4] then track.stacked[i]=true continue end
            track.stacked[j]=true
        end
        previous[lane]=i
    end
    if checks then assert(holdIndex==#checks,"Player holds differ from the section timing data") end
    for _,rule in track.gameplay.drain or {} do add("drain",rule[1],rule) end
    for _,rule in track.gameplay.gainLimit or {} do add("gainLimit",rule[1],rule[2]) end
    for _,rule in track.gameplay.laneShake or {} do add("laneShake",rule[1],rule[2]) end
    for _,ms in track.gameplay.resetHealth or {} do add("reset",ms,ms) end
    for _,rule in track.gameplay.beatLights or {} do add("beatLights",rule[1],rule) end
    for _,rule in track.gameplay.playerAlpha or {} do add("playerAlpha",rule[1],rule[2],rule[3],1,"sine","Out") end
    for _,rule in track.gameplay.staggerAlpha or {} do
        for lane=0,3 do
            add("reveal"..lane,rule[1]+(if rule[2]==1 then lane*100 else 0),rule[2],rule[3],1)
        end
    end
    for _,rule in track.gameplay.hudAlpha or {} do add("hudAlpha",rule[1],rule[2],rule[3],1,"quad","In") end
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
if #tracks==0 then
    title.Text="No rehearsal tracks. Rebuild the place with a song library."
    controls.Visible=false
    viewport.Visible=false
    layout()
    inputs:Destroy()
    audio:Destroy()
    return
end
local index,generation,pos,preroll = 1,0,0,0
local paused,ready,finished = false,false,false
local get: any
local film: {any} = {}
local images: {[string]: ImageLabel} = {}
local markers: {any}, pool: {any}, taken: {[number]: boolean} = {},{},{}
local hitUntil: {number}, holds: {any} = {},{}
local held: {[number]: boolean} = {}
local hitWindow = 145
local health,hits,misses,judge,first = 1,0,0,1,1
local collected, lastReset = 0,-1
local ending: string? = nil
local reduced = GuiService.ReducedMotionEnabled
local playButton: TextButton
local currentRoom: Model? = nil
local templates: {[string]: Model} = {}
local lights: {BasePart} = {}
local lamps: {[number]: PointLight} = {}
local roomLook: any = nil
local rifts: {{part: BasePart, origin: CFrame, phase: number}} = {}
local pilot: any = nil
local track: any

local function laneX(lane: number, single: boolean, viewportWidth: number, hud: number, hudShift: number): number
    if lane < 4 then
        return 0.087 + lane * 0.092
    end
    local frameWidth = math.max(1, viewportWidth * hud)
    local spacingPixels = math.max(44, frameWidth * 0.092)
    local groupHalfWidth = (spacingPixels * 3 + 44) / 2
    local origin = viewportWidth * (0.5 + hudShift)
    local preferred = origin + (if single then 0 else 0.275 * frameWidth)
    local edge = math.min(groupHalfWidth, viewportWidth / 2)
    local center = math.clamp(preferred, edge, viewportWidth - edge)
    return 0.5 + (center - origin + (lane - 5.5) * spacingPixels) / frameWidth
end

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
        image.ScaleType=Enum.ScaleType.Fit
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
    skip.Position,skip.Size=UDim2.fromScale(.98,.98),UDim2.fromOffset(170,44)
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
        local frame=math.clamp(math.floor((pos+preroll)*clip.fps/1000),0,clip.frameCount-1)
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

local function splitBackdrop(room: Model)
    -- ViewportFrames don't draw in-world GUI surfaces. The far scenery and the
    -- foreground share a camera, with the film between their two depth ranges.
    local far = Instance.new("ViewportFrame")
    far.Name = "Distance"
    far.BackgroundColor3 = stage.BackgroundColor3
    far.Size = stage.Size
    far.CurrentCamera = camera
    far.ZIndex = 0
    local background = Instance.new("WorldModel")
    background.Parent = far
    for _,part in room:GetDescendants() do
        if part:IsA("BasePart") and part.Position.Z < -9 and part.Name~="Floor" and part.Name~="RiverBank" then
            part.Parent = background
        end
    end
    far.Parent = viewport
    stage.BackgroundTransparency = 1
    distance = far
end

local function softenBackdrop(room: Model)
    local name = room.Name
    local gallery = name == "WhiteGallery"
    if not gallery and name ~= "17Buck" and name ~= "Buck" and name ~= "Buck2" and name ~= "White" then return end
    if room:GetAttribute("SceneVersion") ~= 2 or room:GetAttribute("ProfileVersion") ~= 3
        or room:GetAttribute("Grade") ~= "paper" then return end
    local props = room:FindFirstChild("Scenery")
    if not props then return end
    local labels = if gallery then {"RearWall", "ReturnWall", "Ceiling"}
        else {"Floor", "Sweep", "Cyclorama", "Wing", "Canopy"}
    local material = if gallery then Enum.Material.SmoothPlastic else Enum.Material.Neon
    local level = if gallery then 253 else 239
    local shade = if gallery then Color3.fromRGB(174, 174, 174) else Color3.fromRGB(146, 146, 146)
    for _, part in props:GetChildren() do
        if not part:IsA("BasePart") or part.Transparency ~= 0 or part.Material ~= material
            or not table.find(labels, part.Name) then continue end
        local c = part.Color
        if c.R == c.G and c.G == c.B and math.round(c.R * 255) == level then
            part.Material = Enum.Material.SmoothPlastic
            part.Color = shade
        end
    end
end

local function showRoom(name: string?)
    if name == (currentRoom and currentRoom.Name) then return end
    local previous = currentRoom
    local nextRoom = if name then templates[name]:Clone() else nil
    table.clear(lights)
    table.clear(lamps)
    table.clear(rifts)
    roomLook=nil
    if distance then distance:Destroy() distance=nil end
    stage.BackgroundTransparency=0
    if nextRoom then
        nextRoom:PivotTo(CFrame.identity)
        local ambient = nextRoom:GetAttribute("ViewportAmbient")
        local keyLight = nextRoom:GetAttribute("LightColor")
        local direction = nextRoom:GetAttribute("LightDirection")
        local sky = nextRoom:GetAttribute("SkyColor")
        stage.Ambient = if typeof(ambient)=="Color3" then ambient else Color3.fromRGB(196,192,187)
        stage.LightColor = if typeof(keyLight)=="Color3" then keyLight else Color3.fromRGB(230,215,196)
        stage.LightDirection = if typeof(direction)=="Vector3" then direction else Vector3.new(-0.35,-0.7,-0.65)
        stage.BackgroundColor3 = if typeof(sky)=="Color3" then sky else Color3.new()
        stage.ImageColor3 = Color3.new(1,1,1)
        stage.Visible = nextRoom:GetAttribute("Grade")~="void"
        softenBackdrop(nextRoom)
        if StageLook then roomLook=StageLook.mount(stage,nextRoom) end
        local scenery=nextRoom:FindFirstChild("Scenery")
        if scenery and track.gameplay.beatLights then
            for i=1,8 do
                local part=scenery:FindFirstChild(`BeatLight{i}`)
                if part and part:IsA("BasePart") then
                    lights[i]=part
                    lamps[i]=part:FindFirstChildWhichIsA("PointLight")
                end
            end
        end
        if scenery and name=="GuardianRed" then
            for _,part in scenery:GetChildren() do
                if part.Name~="Rift" or not part:IsA("BasePart") then continue end
                local phase=part:GetAttribute("Phase")
                if typeof(phase)=="number" then
                    table.insert(rifts,{part=part,origin=part.CFrame,phase=phase})
                end
            end
        end
        for _,cue in track.scene.cues do
            if cue.composition=="background" and cue.kind=="video" then
                splitBackdrop(nextRoom)
                break
            end
        end
        nextRoom.Parent = world
    end
    gui:SetAttribute("ClockTime",if nextRoom then nextRoom:GetAttribute("ClockTime") else nil)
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
            if pair[1].kind == "video" and not pair[1].clip then pair[2]:Pause() end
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

local SongHealth = {}
local healthFrame: any = {}

function SongHealth.gainBlocked(gate: any, ms: number, current: number): boolean
    local active = false
    for _, change in ipairs(gate.domain) do
        if ms < change[1] then break end
        active = change[2]
    end
    return active and current > gate.stopThreshold
end

function SongHealth.advance(frame: any, program: any, ms: number, current: number): number
    -- Psych runs onUpdate with the last published step, then advances the beat before judging notes.
    local previous = frame.ms
    local updateMs = if previous == nil or ms < previous then ms else previous
    frame.ms = ms
    if program.gainGate then
        frame.blocked = SongHealth.gainBlocked(program.gainGate, updateMs, current)
    end
    local drain = program.updateDrain
    if drain and updateMs >= drain.startMs and updateMs < drain.endMs and current > drain.stopThreshold then
        current -= drain.amount
    end
    local reset = program.stepReset
    if reset then
        for _, window in ipairs(reset.windows) do
            if updateMs >= window[1] and updateMs < window[2] then current = reset.value break end
        end
    end
    local beat = program.beatAssignment
    if beat and updateMs >= beat.startMs and updateMs < beat.endMs and ms > updateMs then
        for _, window in ipairs(beat.windows) do
            if ms < window[1] then break end
            if updateMs < window[1] and ms < window[2] then
                local sample = if frame.random then frame.random() else math.random()
                current = beat.minimum + sample * (beat.maximum - beat.minimum)
                break
            end
        end
    end
    return current
end

function SongHealth.timed(): boolean
    local program = track.gameplay.health
    return program ~= nil and (program.updateDrain ~= nil or program.gainGate ~= nil
        or program.stepReset ~= nil or program.beatAssignment ~= nil)
end

function SongHealth.update(ms: number)
    if paused or ms < 0 or not SongHealth.timed() then return end
    health = SongHealth.advance(healthFrame, track.gameplay.health, ms, health)
end

function SongHealth.gain(noteMs: number)
    local program = track.gameplay.health
    if program and program.gainGate then
        if healthFrame.blocked == nil then
            healthFrame.blocked = SongHealth.gainBlocked(program.gainGate, pos, health)
        end
        if healthFrame.blocked then return end
    elseif health > get("gainLimit",noteMs,2) then return end
    health = math.min(2,health+0.03)
end

local function applyDamage(event: string, ms: number, noteType: string?)
    local program=track.gameplay.health
    if not program then
        local drain=get("drain",ms,nil)
        if event=="opponentHit" and drain and health>drain[3] and noteType~="No Animation" then
            health=math.max(0,health-drain[2])
        end
        return
    end
    for _,rule in program[event] do
        if rule.excludeNoteType and rule.excludeNoteType==noteType then continue end
        if rule.excludeOpponentIcon and rule.excludeOpponentIcon==program.sourceOpponentIcon then continue end
        if rule.stopThreshold and health<=rule.stopThreshold then continue end
        local amount=rule.amount or 0
        for _,row in rule.amounts or {} do
            if row[1]>ms then break end
            amount=row[2]
        end
        if amount~=0 then health=math.max(rule.clampMinimum or 0,health-amount) end
    end
end

local function miss(ms: number, noteType: string?)
    misses+=1
    health=math.max(0,health-.04)
    applyDamage("noteMiss",ms,noteType)
end

local function releasedEarly(note: any, ms: number, stepMs: number?): boolean
    if stepMs then
        -- Codename checks held input at segment starts and stops building at 10 ms remaining.
        local last=math.ceil((note[4]-10)/stepMs)-1
        return ms<=note[1]+last*stepMs
    end
    return ms<note[1]+math.max(0,note[4]-95)
end

local function releaseHold(lane: number)
    local note=holds[lane]
    holds[lane]=nil
    if not note then return end
    local check=track.holdChecks[note]
    local early=if check then pos<=check else releasedEarly(note,pos,track.gameplay.codenameStepMs)
    if early then miss(pos,note[5]) end
end

local function listen(lane: number, down: boolean)
    held[lane]=down
    if not ready or paused or pos<0 or finished then return end
    if audio.IsPlaying then pos=audio.TimePosition*1000 end
    if not down then
        releaseHold(lane)
        return
    end
    hitUntil[lane+4] = pos+95
    local best: number? = nil
    local dist=math.huge
    for i=judge,#track.notes do
        local n=track.notes[i]
        if n[1]>pos+hitWindow then break end
        if not taken[i] and n[2]==1 and n[3]==lane and n[1]>=pos-hitWindow and math.abs(n[1]-pos)<dist then
            best,dist=i,math.abs(n[1]-pos)
            if track.gameplay.sectionClock then break end
        end
    end
    if best then
        taken[best] = true
        local note=track.notes[best]
        local stepMs=track.gameplay.codenameStepMs
        if note[4]>0 and track.holdChecks[note]~=false and (not stepMs or (note[4]>stepMs*.75 and note[4]>10)) then
            holds[lane]=note
        end
        hits+=1
        SongHealth.gain(note[1])
        if note[5]=="CustardNote" and note[4]==0 and track.gameplay.custard then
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
    healthFrame={ms=pos}
    lastReset=get("reset",pos,-1)
    collected,ending=0,nil
    gui:SetAttribute("Collected",0)
    gui:SetAttribute("Ending",nil)
    gui:SetAttribute("CollectedAtDecision",nil)
    taken=table.clone(track.stacked)
    table.clear(holds)
    table.clear(hitUntil)
end

local function cueSound(cue: any, path: string, preload: {Instance})
    local obj=Instance.new("AudioPlayer")
    obj.Name=if cue.kind=="video" then "ClipAudio" else "EventSound"
    obj.Asset=path
    obj.Looping=cue.loop==true
    obj.Volume=if cue.muted then 0 else (cue.volume or (if cue.preRoll then .48 else 1))
    obj.PlaybackSpeed=cue.rate or 1
    obj.Parent=media
    local cueWire=Instance.new("Wire")
    cueWire.SourceInstance=obj
    cueWire.TargetInstance=output
    cueWire.Parent=obj
    table.insert(preload,obj)
    return obj
end

local function loadTrack(id: number, start: number?, startPaused: boolean?)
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
    if (track.lateHeads or 0)>0 then
        title.Text=`{track.name}  /  Short recording ({track.lateHeads} notes beyond audio)`
    elseif track.composer then title.Text..=`  /  {track.composer}` end
    score.Text="Loading recording..."
    showRoom(nil)
    table.clear(templates)
    media:ClearAllChildren()
    backFilm:ClearAllChildren()
    table.clear(film)
    table.clear(images)
    back.BackgroundTransparency=0
    for _,pair in pool do pair[1].Visible=false pair[2].Visible=false pair[1].Image=track.skin end
    for _,m in markers do m.Image=track.skin end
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
    for _,uri in track.noteImages or {} do
        local sample=picture(warmup,"NoteSample",uri,1)
        sample.ImageTransparency=.98
        table.insert(preload,sample)
    end
    warmup.Size=UDim2.fromOffset(3,3)
    warmup.Position=UDim2.fromScale(.5,.5)
    preroll=0
    for _,cue in track.scene.cues do
        if track.pilot and cue.preRoll then continue end
        local obj: any
        local pair: any={cue}
        if cue.kind=="sound" then
            obj=cueSound(cue,cue.path,preload)
        elseif cue.kind=="video" and cue.clip then
            local clip=cue.clip
            obj=box(if cue.composition=="background" then backFilm else media,"Clip",1)
            pair.pages={}
            for _,path in clip.pages do
                local image=picture(warmup,"Page",path,1)
                image.ImageRectSize=Vector2.new(clip.frameSize[1],clip.frameSize[2])
                image.ScaleType=if cue.stretch then Enum.ScaleType.Stretch else Enum.ScaleType.Fit
                image.ImageTransparency=.98
                table.insert(pair.pages,image)
                table.insert(preload,image)
            end
            if not cue.muted and clip.audio then
                local sound=table.clone(cue)
                sound.kind="sound"
                table.insert(film,{sound,cueSound(cue,clip.audio,preload)})
            end
        elseif cue.kind=="video" then
            obj=Instance.new("VideoFrame")
            obj.Name="Clip"
            obj.Video=cue.path
            obj.Looped=cue.loop==true
            obj.Volume=if cue.muted then 0 else (cue.volume or (if cue.preRoll then .48 else 1))
            obj.Size=UDim2.fromScale(1,1)
            obj.BackgroundTransparency=1
            obj.Parent=if cue.composition=="background" then backFilm else media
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
        if cue.preRoll then preroll=math.max(preroll,cue["end"]+(cue.postRoll or 0)) end
        pair[2]=obj
        table.insert(film,pair)
    end
    if track.pilot then
        local valid,problem=pcall(setupPilot,preload,warmup)
        if not valid then
            clearPilot()
            preroll=0
            mediaError(`Intro unavailable. Starting the song. {problem}`)
        end
    end
    get=timeline(track)
    local failed=0
    local ok,err=pcall(function()
        ContentProvider:PreloadAsync(preload,function(_,status)
            if status~=Enum.AssetFetchStatus.Success then failed+=1 end
        end)
    end)
    if generation~=session then return end
    local deadline=os.clock()+5
    local missing=0
    repeat
        missing=0
        for _,sample in warmup:GetChildren() do
            if sample:IsA("ImageLabel") and not sample.IsLoaded then missing+=1 end
        end
        if missing==0 then break end
        RunService.PreRender:Wait()
        if generation~=session then return end
    until os.clock()>=deadline
    local preloadedPages=0
    if generation==session and pilot then
        for _,sample in pilot.samples do if sample.IsLoaded then preloadedPages+=1 end end
    end
    for _,pair in film do
        for _,image in pair.pages or {} do
            image.Visible=false
            image.Parent=pair[2]
            if not image.IsLoaded and pair[1].preRoll then preroll=0 end
        end
    end
    warmup:Destroy()
    if not ok then warn(err) mediaError("Some media could not load. Playback may be incomplete.") end
    -- A long recording can still be decoding after PreloadAsync returns.
    local readyBy=os.clock()+12
    local function waitingForAudio(): boolean
        if not audio.IsReady or audio.TimeLength<=0 then return true end
        if pilot and pilot.audio and not pilot.audio.IsReady then return true end
        for _,pair in film do
            if pair[1].kind=="sound" and not pair[2].IsReady then return true end
        end
        return false
    end
    while waitingForAudio() and os.clock()<readyBy do
        RunService.PreRender:Wait()
        if generation~=session then return end
    end
    if not audio.IsReady or audio.TimeLength<=0 then
        clearPilotIntro()
        score.Text="Recording unavailable"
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
        local cue,obj=pair[1],pair[2]
        if (cue.kind=="video" and not cue.clip and not obj.IsLoaded) or (cue.kind=="sound" and not obj.IsReady) then
            missing+=1
            if cue.preRoll then preroll=0 end
        end
    end
    if missing>0 then mediaError("Some media could not load. Replay to try again.") end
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
    paused=startPaused==true
    viewport.Visible=true
    ready=true
    seek(start or -preroll)
    gui:SetAttribute("TrackIndex",index)
    gui:SetAttribute("TrackName",track.name)
    gui:SetAttribute("ChartKey",track.id)
end

local function approach(rule: any, delta: number, scroll: number): (number,number)
    if not rule or rule.kind~="motion" or reduced or delta<=0 or scroll<=0 then return 0,0 end
    local window=rule.returnMs/scroll
    -- Use the same 60 Hz reference samples as the loader, independent of the device's refresh rate.
    local decay=1-math.clamp(rule.rate/60,0,rule.maxRatio)
    local tail=decay^(window*.06)
    local weight=(decay^(math.max(0,window-delta)*.06)-tail)/(1-tail)
    return rule.offsetY*weight/720,rule.angle*weight
end

local function tickNotes(ms: number, bpm: number, hud: number, hudShift: number)
    SongHealth.update(ms)
    local reset=get("reset",ms,-1)
    if reset>lastReset then health=1 lastReset=reset end
    local target=track.gameplay.custard
    if target and not ending and ms>=target.ending then
        ending=if collected==target.goal then "good" else "bad"
        gui:SetAttribute("CollectedAtDecision",collected)
        if ending=="bad" then health=.01 end
        gui:SetAttribute("Ending",ending)
    end
    while judge<=#track.notes do
        local n=track.notes[judge]
        if n[1]>=ms-hitWindow then break end
        if n[2]==1 and not taken[judge] then
            miss(n[1],n[5])
        end
        judge+=1
    end
    while first<=#track.notes do
        local n=track.notes[first]
        if n[1]>ms then break end
        if n[2]==0 then
            local timed=SongHealth.timed()
            if timed and paused then break end
            hitUntil[n[3]]=n[1]+math.max(n[4],110)
            applyDamage("opponentHit",if timed then ms else n[1],n[5])
        end
        first+=1
    end
    local positions={}
    local wave=track.gameplay.laneWave
    local y=if wave then 0 else get("camHUD.y",ms,get("camGame.y",ms,0))/720
    local scroll=track.speed*get("scroll",ms,1)
    local speed=scroll*0.45/720
    local width=0.072
    local jitter=if reduced then 0 else get("laneShake",ms,0)
    local hideLeft=track.single or track.gameplay.hideOpponent
    local laneAlpha=get("laneAlpha",ms,1)*get("hudAlpha",ms,1)
    local playerAlpha=laneAlpha*get("playerAlpha",ms,1)
    for lane=0,7 do
        local receiver=markers[lane+1]
        local x=laneX(lane,track.single,viewport.AbsoluteSize.X,hud,hudShift)
        local off=0
        if wave and ms>=wave[1] and ms<wave[2] and not reduced then
            off=wave[3]*math.cos((ms/900*bpm/50+lane*wave[4])*math.pi)/720
        end
        local base=0.135+off+(if reduced then 0 else y)
        if lane>=4 and jitter>0 then
            local space=math.max(0,.092-44/math.max(1,viewport.AbsoluteSize.X*hud))
            x+=math.clamp(math.noise(math.floor(ms/32)*.33,lane+0.25)*jitter/1280,-space/2,space/2)
            base+=math.noise(math.floor(ms/32)*.33,lane+0.75)*jitter/720
        end
        if lane>=4 then pads[lane-3].Position=UDim2.fromScale(x,0) end
        local opacity=if lane>=4 then playerAlpha else laneAlpha
        if lane>=4 and track.gameplay.staggerAlpha then opacity*=get("reveal"..(lane-4),ms,1) end
        positions[lane]={x,base,opacity}
        receiver.Visible=not hideLeft or lane>=4
        receiver.ImageTransparency=1-opacity
        receiver.Position=UDim2.fromScale(x,base)
        local hold=holds[lane-4]
        local lit=(hitUntil[lane] or -math.huge)>ms or (hold and hold[1]+hold[4]>math.max(0,ms))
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
        local rules=track.gameplay.gimmicks
        if delta*speed>(if rules then 1.5 else 1) then break end
        if track.stacked[i] or (hideLeft and note[2]==0) or delta+note[4]<-hitWindow then continue end
        local rule=rules and rules[note[5]]
        if rule and rule.side~="both" and (rule.side=="player")~=(note[2]==1) then rule=nil end
        local offset,spin=approach(rule,delta,scroll)
        local lane=note[2]*4+note[3]
        local p=positions[lane]
        local top=p[2]+math.max(0,delta*speed)+offset
        active+=1
        local pair=pool[active] or makeNote(active)
        local head,tail=pair[1],pair[2]
        local headImage=rule and track.noteImages and track.noteImages[note[5]]
        local special=track.custardSkin and note[5]=="CustardNote" and note[2]==1
        head.Image=headImage or (if special then track.custardSkin else track.skin)
        head.ImageRectSize=if headImage then Vector2.zero else Vector2.new(96,96)
        head.ImageRectOffset=if headImage then Vector2.zero else Vector2.new(note[3]*96,96)
        head.Rotation=spin
        local alpha=p[3]*(if rule then rule.alpha or 1 else 1)
        head.ImageTransparency=1-alpha
        head.Visible=not taken[i] and (if note[2]==1 then i>=judge and delta>=-hitWindow else delta>=0)
        local size=width*(if rule then rule.scale or 1 elseif special then .7 else 1)
        head.Size=UDim2.fromScale(size,size*16/9)
        head.Position=UDim2.fromScale(p[1],top)
        tail.Visible=note[4]>0 and delta+note[4]>0
        if tail.Visible then
            tail.BackgroundTransparency=1-alpha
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
        local offset=if cue.preRoll then -preroll else 0
        local start,stop=cue.time+offset,cue["end"]+offset
        local active=ms>=start and ms<stop and (not cue.preRoll or ms<0)
            and (not cue.ending or cue.ending==ending)
            and not (reduced and (cue.motion or cue.composition=="background"))
        local elapsed=ms-start
        local playhead=math.max(0,(ms-offset-(cue.playbackOrigin or cue.time))*(cue.rate or 1))
        local opacity=cue.opacity or 1
        if cue.fadeIn and cue.fadeIn>0 then opacity*=math.clamp(elapsed/cue.fadeIn,0,1) end
        if cue.fadeOut and cue.fadeOut>0 then opacity*=math.clamp((stop-ms)/cue.fadeOut,0,1) end
        if cue.kind=="sound" then
            local time=playhead/1000
            if active and obj.IsReady and obj.TimeLength>0 and (cue.loop or time<obj.TimeLength) then
                if cue.loop then time%=obj.TimeLength end
                if paused and obj.IsPlaying then obj:Stop() end
                local drift=math.abs(obj.TimePosition-time)
                if (not obj.IsPlaying and drift>.001) or drift>.05 then obj.TimePosition=time end
                if not paused and not obj.IsPlaying then obj:Play() end
            else
                if obj.IsPlaying then obj:Stop() end
                obj.TimePosition=0
            end
        elseif cue.kind=="video" and cue.clip then
            obj.Visible=active
            if not active then continue end
            local clip=cue.clip
            if cue.loop then playhead%=clip.durationMs end
            local frame=math.min(clip.frameCount-1,math.floor(playhead*clip.fps/1000))
            local cells=clip.cols*clip.rows
            local page=pair.pages[frame//cells+1]
            if page~=pair.current then
                if pair.current then pair.current.Visible=false end
                page.Visible=true
                pair.current=page
            end
            local cell=frame%cells
            page.ImageRectOffset=Vector2.new((cell%clip.cols)*clip.frameSize[1],(cell//clip.cols)*clip.frameSize[2])
            page.ImageTransparency=1-opacity
        elseif cue.kind=="video" then
            obj.Visible=active and obj.IsLoaded
            if obj.Visible and obj.TimeLength>0 then
                local time=playhead/1000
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
local function drawFlash(layer: Frame, flash: any, ms: number, floor: number)
    local alpha=0
    if flash and ms<flash[1]+flash[2]+1000 then
        local t=math.clamp((ms-flash[1])/flash[2],0,1)
        local eased=TweenService:GetValue(t,Enum.EasingStyle.Quad,Enum.EasingDirection.Out)
        alpha=if flash[4] then eased else 1-eased
    end
    layer.BackgroundColor3=if flash and alpha>0 then flash[3] else ink
    layer.BackgroundTransparency=if reduced then 1 else 1-math.max(alpha,floor)
end

local function draw(ms: number)
    showRoom(get("room",ms,track.scene.room))
    local bpm=get("tempo",ms,track.bpm)
    local pulse=get("pulse",ms,nil)
    local strength=if pulse and not reduced then math.exp((pulse[1]-ms)/160) else 0
    local beat=musicBeat(track.gameplay.sectionClock,ms,bpm,get("beatOffset",ms,0))
    local bop=get("bop",ms,nil)
    local gameRatio,hudRatio,suspended=renderedZoom(get,ms)
    local kick=if bop and not reduced and not suspended then math.exp(-(beat%bop[1])*60000/bpm/160)*(bop[2] or 1) else 0
    local zoom=if reduced then 1 else math.clamp(gameRatio+kick*.015+(if pulse then pulse[2]*strength else 0),0.5,2.5)
    local x,y=if reduced then 0 else get("x",ms,0),if reduced then 0 else get("y",ms,0)
    if not reduced then
        x+=get("camGame.x",ms,0)/1280
        y+=get("camGame.y",ms,0)/720
    end
    local shake=get("shake",ms,nil)
    if not reduced and shake and shake[1]>ms then x+=math.sin(ms*0.135)*shake[2] y+=math.sin(ms*0.091)*shake[2] end
    local roll=if reduced then 0 else get("camGame.angle",ms,0)
    drawPilot()
    for _,rift in rifts do
        local phase=ms*.0048-rift.phase
        rift.part.CFrame=if reduced then rift.origin else rift.origin+Vector3.new(.35*math.sin(phase),.21*math.cos(phase*2),0)
    end
    camera.FieldOfView=math.clamp(35/zoom,20,if track.gameplay.renderedZoom then 70 else 43)
    camera.CFrame=CFrame.lookAt(Vector3.new(-x*14,5.8+y*4,22),Vector3.new(-x*33,3.95+y*13,0))*CFrame.Angles(0,0,math.rad(roll))
    if roomLook then
        StageLook.draw(roomLook,ms,beat,strength,get("light",ms,nil),get("transition",ms,nil),templates,reduced)
    elseif not StageLook then
        local light=get("light",ms,0)
        stage.ImageColor3=if reduced or light<=0 then Color3.new(1,1,1) else lightColors[(light-1)%#lightColors+1]
    end
    local pattern=get("beatLights",ms,nil)
    if pattern then
        local mode=pattern[2]
        local index=math.floor(beat)-pattern[3]
        for i,part in lights do
            local active=mode==0 or (mode==1 and index%8==i-1) or (mode==2 and (index+i-1)%2==0) or (mode==3 and index%2==0)
            local glow=if reduced then .53 elseif active then .2+.8*math.exp(-(beat%1)*4) else .06
            part.Transparency=.88*(1-glow)
            local lamp=lamps[i]
            if lamp then
                lamp.Brightness=glow*1.35
                lamp.Enabled=glow>.08
            end
        end
    end
    local hud=if reduced then 1 else math.clamp(hudRatio+kick*.03+(if pulse then pulse[3]*strength else 0),0.65,1.5)
    local hudShift=if reduced then 0 else get("camHUD.x",ms,0)/1280
    lanes.Position=UDim2.fromScale(0.5+hudShift,0.5)
    lanes.Size=UDim2.fromScale(hud,hud)
    lanes.Rotation=if reduced then 0 else get("camHUD.angle",ms,0)
    lanes.Visible=ms>=0
    shades.BackgroundTransparency=1-math.max(get("fade",ms,0),get("stageFade",ms,0))
    screenFade.BackgroundTransparency=1-get("screenFade",ms,0)
    local widgetOpacity=get("widgetAlpha",ms,1)
    meter.BackgroundTransparency=1-widgetOpacity
    healthFill.BackgroundTransparency=1-widgetOpacity
    local bars=get("bars",ms,0)
    topBar.Size,bottomBar.Size=UDim2.fromScale(1,bars),UDim2.fromScale(1,bars)
    drawFlash(underFlash,get("underFlash",ms,nil),ms,if track.gameplay.lightPulse then .08*strength else 0)
    drawFlash(flare,get("flash",ms,nil),ms,0)
    caption.Text=get("caption",ms,"")
    caption.Visible=caption.Text~=""
    tickNotes(ms,bpm,hud,hudShift)
    drawMedia(ms)
    if distance then
        distance.Ambient=stage.Ambient
        distance.LightColor=stage.LightColor
        distance.LightDirection=stage.LightDirection
        distance.ImageColor3=stage.ImageColor3
        distance.BackgroundColor3=stage.BackgroundColor3
        distance.Visible=stage.Visible
    end
    heal.Visible=track.gameplay.spaceHeal~=nil and ms>=0
    healthFill.Size=UDim2.fromScale(health/2,1)
    local s=math.floor(math.abs(ms)/1000)
    local stamp=string.format("%s%d:%02d",if ms<0 then "Intro " else "",s//60,s%60)
    local hitLabel=if hits==1 then "hit" else "hits"
    local missLabel=if misses==1 then "miss" else "misses"
    score.Text=`{stamp}   {hits} {hitLabel}   {misses} {missLabel}`
    if track.gameplay.custard then score.Text..=`   {collected}/{track.gameplay.custard.goal} custards` end
    playButton.Text=if finished then "Replay" elseif paused then "Play" else "Pause"
    buttons[6].Text=if ms<0 then "Skip" else "+10 s"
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
local cameraKeys: {[Enum.KeyCode]: (number,boolean)->()}={}
for i,keys in {{key.D,key.Left,key.DPadLeft},{key.F,key.Down,key.DPadDown},{key.J,key.Up,key.DPadUp},{key.K,key.Right,key.DPadRight}} do
    local marker=picture(lanes,"Receiver"..i,"",2)
    marker.AnchorPoint=Vector2.new(0.5,0.5)
    marker.ImageRectSize=Vector2.new(96,96)
    table.insert(markers,marker)
    local pad=text(lanes,"Tap"..i,4,14,true)
    pad.BackgroundTransparency=1
    pad.AnchorPoint=Vector2.new(0.5,0)
    pad.Size=UDim2.new(0,44,1,0)
    pad.Selectable=false
    table.insert(pads,pad)
    local pressed: {[number]: boolean}={}
    local function update(source: number, down: boolean)
        local before=next(pressed)~=nil
        if down then pressed[source]=true else pressed[source]=nil end
        local after=next(pressed)~=nil
        if before~=after then listen(i-1,after) end
    end
    for j,code in keys do
        if code==key.Left or code==key.Right then
            -- Studio's default camera can consume horizontal arrows before an action sees them.
            cameraKeys[code]=update
        else
            bind(`Lane{i}Key{j}`,{code},function() update(j,true) end,nil,function() update(j,false) end)
        end
    end
    bind(`Lane{i}Touch`,{},function() update(0,true) end,pad,function() update(0,false) end)
end
local function sampleCameraKeys()
    local allowed=not GuiService.MenuIsOpen and not GuiService.SelectedObject and not UserInputService:GetFocusedTextBox()
    for code,update in cameraKeys do
        update(2,allowed and UserInputService:IsKeyDown(code))
    end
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
        backFilm:ClearAllChildren()
        table.clear(film)
        table.clear(images)
        local warmup=back:FindFirstChild("Warmup")
        if warmup then warmup:Destroy() end
        showRoom(nil)
        viewport.Visible=false
        notice.Visible=false
        meter.BackgroundTransparency=0
        healthFill.BackgroundTransparency=0
        score.Text="Stopped"
        playButton.Text="Replay"
        gui:SetAttribute("Stopped",true)
        gui:SetAttribute("Collected",0)
        gui:SetAttribute("Ending",nil)
        gui:SetAttribute("CollectedAtDecision",nil)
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
    if action=="Motion" then
        reduced=not reduced
        buttons[9].Text=if reduced then "Still" else "Motion"
        return
    end
    if not ready then return end
    if action=="Pause" then
        if finished then
            if track.pilot then loadTrack(index) else paused=false seek(-preroll) end
            return
        end
        if paused then sampleCameraKeys() end
        paused=not paused
        if not paused then
            -- Pauses freeze scoring. A hold continues if any binding is down at resume.
            for lane=0,3 do if not held[lane] then releaseHold(lane) end end
        end
        local playing=if pilot and pilot.active then pilot.audio else audio
        if paused then
            playing:Stop()
            if pilot and pilot.active and not pilot.ended then
                pos=playing.TimePosition*1000-preroll
            elseif pos>=0 then
                pos=playing.TimePosition*1000
            end
            drawMedia(pos)
        elseif (pilot and pilot.active and not pilot.ended) or pos>=0 then
            playing:Play()
        end
    elseif action=="Seek" and type(value)=="number" and math.abs(value)<math.huge then
        if value<0 and track.pilot and not (pilot and pilot.audio) then
            loadTrack(index,value,paused)
        else
            seek(value)
        end
    elseif action=="Back" then seek(math.max(0,pos-10000))
    elseif action=="Forward" then seek(if pos<0 then 0 else pos+10000)
    end
end

local labels={"Pack","Prev","Next","-10 s","Pause","+10 s","Replay","Stop","Motion"}
local actions={"Pack","Prev","Next","Back","Pause","Forward","Replay","Stop","Motion"}
local shortcuts={{key.M,key.ButtonX},{key.Q,key.ButtonL1},{key.E,key.ButtonR1},{key.Z,key.ButtonL2},{key.P,key.ButtonB},{key.X,key.ButtonR2},{key.T},{key.G},{key.R,key.ButtonL3}}
for i,action in actions do
    local b=text(controls,action,1,14,true)
    buttons[i]=b
    b.SelectionOrder=i
    b.Text=labels[i]
    b.BackgroundColor3=Color3.fromHex("1D2633")
    b.AutoButtonColor=false
    local outline=Instance.new("UIStroke")
    outline.ApplyStrokeMode=Enum.ApplyStrokeMode.Border
    outline.Color=Color3.fromHex("8292A5")
    outline.LineJoinMode=Enum.LineJoinMode.Miter
    outline.BorderStrokePosition=Enum.BorderStrokePosition.Inner
    outline.Parent=b
    if action=="Pause" then playButton=b b.BackgroundColor3=acid b.TextColor3=dark end
    if action=="Motion" then b.Text=if reduced then "Still" else "Motion" end
    local baseColor=b.BackgroundColor3
    local focused=false
    local down=false
    local function paint()
        b.BackgroundColor3=if down then Color3.fromHex("314155")
            elseif focused then Color3.fromHex("263445") else baseColor
        b.TextColor3=if action=="Pause" and not down and not focused then dark else ink
        outline.Color=if focused then acid else Color3.fromHex("8292A5")
        outline.Thickness=if focused then 2 else 1
    end
    b.SelectionGained:Connect(function() focused=true paint() end)
    b.SelectionLost:Connect(function() focused=false paint() end)
    b.MouseEnter:Connect(function() focused=true paint() end)
    b.MouseLeave:Connect(function() focused=false paint() end)
    b.InputBegan:Connect(function(input)
        if input.UserInputType==Enum.UserInputType.MouseButton1 or input.UserInputType==Enum.UserInputType.Touch then
            down=true paint()
        end
    end)
    b.InputEnded:Connect(function(input)
        if input.UserInputType==Enum.UserInputType.MouseButton1 or input.UserInputType==Enum.UserInputType.Touch then
            down=false paint()
        end
    end)
    local function run() command(action) end
    b.Activated:Connect(run)
    bind(action,shortcuts[i],run)
end
back:GetPropertyChangedSignal("AbsoluteSize"):Connect(layout)
layout()
local bus=Instance.new("BindableEvent")
bus.Name="Control"
bus.Event:Connect(command)
bus.Parent=gui
audio.Ended:Connect(function()
    if ready and not paused and pos>=0 and not audio.IsPlaying then finish() end
end)
local renderer=RunService.PreRender:Connect(function(dt)
    sampleCameraKeys()
    if not ready or finished then return end
    if not paused then
        if pilot and pilot.active then
            local elapsed=pilot.audio.TimePosition*1000
            local clip=track.pilot.cutscene
            if pilot.ended then elapsed=math.max(pilot.audio.TimeLength*1000,pos+preroll+dt*1000) end
            if elapsed>=clip.durationMs then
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
