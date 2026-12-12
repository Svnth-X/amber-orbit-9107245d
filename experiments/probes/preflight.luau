--!strict
-- Read-only diagnostic for the Frost client. Does not require game modules,
-- invoke gameplay handlers, change settings, create Instances, or send remotes.
-- Executor debug APIs cross an untyped boundary; validate the shapes below.

local Players = game:GetService("Players")
local EXPECTED_PLACE_ID = 13042495892

local function countKeys(value: any): number
	local count = 0
	for _ in pairs(value) do
		count += 1
	end
	return count
end

local function inspect(): any
	local report: any = {
		ok = false,
		placeId = game.PlaceId,
		placeVersion = game.PlaceVersion,
		functions = {},
		pools = {},
		blockers = {},
	}
	if game.PlaceId ~= EXPECTED_PLACE_ID then
		table.insert(report.blockers, "wrong-place")
		return report
	end

	local executor: any = getgenv()
	local getEnvironment = executor.getsenv
	local getUpvalues = debug.getupvalues
	if type(getEnvironment) ~= "function" or type(getUpvalues) ~= "function" then
		table.insert(report.blockers, "missing-introspection")
		return report
	end

	local player = Players.LocalPlayer
	local playerScripts = player and player:FindFirstChild("PlayerScripts")
	local client = playerScripts and playerScripts:FindFirstChild("Client")
	if not client then
		table.insert(report.blockers, "client-script-missing")
		return report
	end

	local environment: any = getEnvironment(client)
	if type(environment) ~= "table" then
		table.insert(report.blockers, "client-environment-missing")
		return report
	end

	for _, name in ipairs({ "loadSong", "parseChart", "startSong", "endSong", "abruptGameEnd" }) do
		local fn = rawget(environment, name)
		if type(fn) ~= "function" then
			table.insert(report.blockers, name .. "-missing")
		else
			report.functions[name] = { source = debug.info(fn, "s"), line = debug.info(fn, "l") }
		end
	end
	if #report.blockers > 0 then
		return report
	end

	local modules: any = nil
	local state: any = nil
	local globals: any = nil
	local moduleMatches = 0
	local stateMatches = 0
	local globalsMatches = 0
	for _, value in pairs(getUpvalues(environment.loadSong)) do
		if type(value) ~= "table" then
			continue
		end
		if type(rawget(value, "NetworkFunctions")) == "table" and type(rawget(value, "songIds")) == "table" then
			modules = value
			moduleMatches += 1
		end
		if type(rawget(value, "loadedSong")) == "boolean" and type(rawget(value, "inSong")) == "boolean" then
			state = value
			stateMatches += 1
		end
		if type(rawget(value, "parseChart")) == "function" and type(rawget(value, "UnspawnedNotes")) == "table" then
			globals = value
			globalsMatches += 1
		end
	end
	if moduleMatches ~= 1 or stateMatches ~= 1 or globalsMatches ~= 1 then
		table.insert(report.blockers, "engine-shape-missing-or-ambiguous")
		return report
	end

	report.state = {
		inSong = state.inSong,
		loadedSong = state.loadedSong,
		inSongSelect = state.inSongSelect,
	}
	if state.inSong or state.loadedSong or state.inSongSelect ~= false then
		table.insert(report.blockers, "song-or-selector-active")
	end
	report.stageRemote = tostring(rawget(modules.NetworkFunctions, "stageRemote"))
	if rawget(modules.NetworkFunctions, "stageRemote") ~= nil then
		table.insert(report.blockers, "stage-remote-active")
	end

	for _, name in ipairs({ "Notes", "UnspawnedNotes", "Strums", "Strumlines" }) do
		local pool = rawget(globals, name)
		if type(pool) ~= "table" then
			table.insert(report.blockers, name .. "-missing")
		else
			report.pools[name] = countKeys(pool)
			if report.pools[name] ~= 0 then
				table.insert(report.blockers, name .. "-not-empty")
			end
		end
	end

	local listeners = rawget(modules.NetworkFunctions, "remoteListen")
	if type(listeners) ~= "table" or type(rawget(listeners, "Start")) ~= "function" then
		table.insert(report.blockers, "start-listener-missing")
	end
	local songPlayer = rawget(globals, "songPlayer")
	if type(songPlayer) ~= "table" then
		table.insert(report.blockers, "song-player-missing")
	else
		report.songPlayer = { paused = songPlayer.paused, timeLength = songPlayer.timeLength }
		for _, name in ipairs({ "paths", "audios" }) do
			local items = rawget(songPlayer, name)
			if type(items) ~= "table" then
				table.insert(report.blockers, "audio-" .. name .. "-missing")
			else
				report.songPlayer[name] = countKeys(items)
				if report.songPlayer[name] ~= 0 then
					table.insert(report.blockers, "audio-" .. name .. "-not-empty")
				end
			end
		end
		if songPlayer.paused ~= true then
			table.insert(report.blockers, "audio-not-paused")
		end
	end

	report.ok = #report.blockers == 0
	return report
end

local ok, result = pcall(inspect)
if not ok then
	return { ok = false, blockers = { "diagnostic-error" }, error = tostring(result) }
end
return result
