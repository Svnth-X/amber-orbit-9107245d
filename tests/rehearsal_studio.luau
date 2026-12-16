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
local firstCharacter = player.Character
local results = { charts = 0, swaps = 0, videos = 0, images = 0, endings = 0, errors = {} }

local function check(ok, reason)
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

local function checkTrack(id)
    local track = HttpService:JSONDecode(library[`Track{id}`].Value)
    draw("Select", track.id)
    local deadline = os.clock() + 10
    while gui:GetAttribute("TrackIndex") ~= id and os.clock() < deadline do RunService.Heartbeat:Wait() end
    if gui:GetAttribute("TrackIndex") ~= id then error(`Track {id} did not load`) end
    checkMap(track.scene.room)
    check(audio.IsReady and audio.TimeLength > 0, "missing recording")
    local start = gui:GetAttribute("SongMs")
    deadline = os.clock() + 1
    repeat RunService.PreRender:Wait() until gui:GetAttribute("SongMs") > start or os.clock() >= deadline
    check(gui:GetAttribute("SongMs") > start, "clock stalled")
    draw("Pause")
    local previous = track.scene.room
    for _,change in track.scene.changes do
        draw("Seek", change.time)
        checkMap(change.map)
        draw("Seek", change.time - 1)
        checkMap(previous)
        previous = change.map
        results.swaps += 1
    end
    check(gui:GetAttribute("PendingMedia")==0,"preload incomplete")
    for _,obj in stage.Cinematics:GetChildren() do
        if obj:IsA("VideoFrame") then
            check(obj.IsLoaded and obj.TimeLength > 0, `unavailable video {obj.Video}`)
            results.videos += 1
        elseif obj:IsA("ImageLabel") then
            results.images += 1
        end
    end
    if #track.scene.changes > 0 then
        draw("Seek", audio.TimeLength*1000-300)
        draw("Pause")
        deadline = os.clock() + 2
        while not gui:GetAttribute("Finished") and os.clock() < deadline do RunService.Heartbeat:Wait() end
        check(gui:GetAttribute("Finished") and not stage.Visible and #world:GetChildren()==0,"room left after recording")
        checkGround()
        draw("Pause")
        checkMap(track.scene.room)
        results.endings += 1
    end
    checkGround()
    results.charts += 1
end

for i=1,#library:GetChildren() do checkTrack(i) end
return HttpService:JSONEncode(results)
