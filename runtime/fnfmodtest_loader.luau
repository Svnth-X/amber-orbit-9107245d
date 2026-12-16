--!strict
-- PFN Custom FNF songs: local loader for the imported Codename pack.
--
-- Adds one category to Afternight's native song selector and plays a selected
-- imported chart locally through the game's own loadSong/Start path. It never
-- uploads audio, never calls catalog/score/persistence/gameplay remotes on
-- purpose, and never executes Haxe/HScript/Lua from the pack: chart JSON is
-- data, whitelisted HScript calls are counted no-ops (see README.md).
--
-- Locators are resolved by name/shape only (getsenv names, upvalue table
-- shapes, getgc DataManager shape). No source line or upvalue index is used.
-- Executing this file only defines the module (and cleans up a previous
-- instance from an earlier execution); call install()/play() explicitly.

local EXPECTED_PLACE_ID = 13042495892
local GAME_IDENTITY = 2
local DEFAULT_BASE_PATH = "PFNCustomSongs/ImportedMod"
local DEFAULT_MOD_NAME = "PFNCustomSongs"
local MAX_SOURCE_CHARS = 190000
local HEALTH_DRAIN = 0.03
local HEALTH_FLOOR = 0.2
local SOLO_SPOT_MAX_DIST = 18
local GLOBAL_KEY = "__PFNCustomSongsLoader"

-- Executor API access: prefer the shared executor global table (getgenv),
-- fall back to plain globals. All are validated before use.
local executor: any = nil
if type(getgenv) == "function" then
	local okGen, gen = pcall(getgenv)
	if okGen and type(gen) == "table" then
		executor = gen
	end
end
if type(executor) ~= "table" then
	executor = _G
end

local function ex(name: string): any
	local v = rawget(executor, name)
	if v ~= nil then
		return v
	end
	local ok, v2 = pcall(function()
		return executor[name]
	end)
	if ok then
		return v2
	end
	return nil
end

local readfileFn: any = ex("readfile")
local getcustomassetFn: any = ex("getcustomasset")
local hookmetamethodFn: any = ex("hookmetamethod")
local getnamecallmethodFn: any = ex("getnamecallmethod")
local getthreadidentityFn: any = ex("getthreadidentity")
local setthreadidentityFn: any = ex("setthreadidentity")
local getgcFn: any = ex("getgc")
local getsenvFn: any = ex("getsenv")
local getrawmetatableFn: any = ex("getrawmetatable")
local newcclosureFn: any = ex("newcclosure")
local getobjectsFn: any = ex("getobjects")
local globalRequire: any = require

local M: any = {
	VERSION = "1.3.2",
	playing = false,
	lastReport = nil,
	_basePath = DEFAULT_BASE_PATH,
	_modName = DEFAULT_MOD_NAME,
	_installed = nil,
	_installedMods = {},
	_refs = nil,
	_dataManager = nil,
	_dataTable = nil,
	_addedDifficulties = {},
	_reexecCleanup = nil,
}

local activeCtx: any = nil
local manifestCache: any = nil
local stageIndexCache: any = nil
local stageTemplateCache: { [string]: any } = {}
local suppressSelectorReopen = false
local reopenSoloSelector: any = nil

local function countKeys(t: any): number
	if type(t) ~= "table" then
		return -1
	end
	local n = 0
	for _ in pairs(t) do
		n += 1
	end
	return n
end

local function atGameIdentity(fn: any): (boolean, any)
	if type(setthreadidentityFn) ~= "function" then
		return false, "setthreadidentity unavailable"
	end
	local before: any = nil
	if type(getthreadidentityFn) == "function" then
		local okGet, v = pcall(getthreadidentityFn)
		if okGet then
			before = v
		end
	end
	local okSet, setErr = pcall(setthreadidentityFn, GAME_IDENTITY)
	if not okSet then
		return false, "setthreadidentity(" .. GAME_IDENTITY .. ") failed: " .. tostring(setErr)
	end
	local ok, res = xpcall(fn, debug.traceback)
	if before ~= nil then
		local okRestore, restoreErr = pcall(setthreadidentityFn, before)
		if not okRestore then
			return false, "thread identity restore failed: " .. tostring(restoreErr)
		end
	end
	return ok, res
end

-- ---------------------------------------------------------------------------
-- Locators (name/shape only)
-- ---------------------------------------------------------------------------

local function upvalueValues(fn: any): { any }
	local out: { any } = {}
	if type(debug.getupvalues) == "function" then
		local ok, t = pcall(debug.getupvalues, fn)
		if ok and type(t) == "table" then
			for _, v in pairs(t) do
				table.insert(out, v)
			end
			return out
		end
	end
	local okInfo, count = pcall(debug.info, fn, "u")
	if okInfo and type(count) == "number" then
		for i = 1, count do
			local ok, a, b = pcall(debug.getupvalue, fn, i)
			if ok then
				if type(a) == "string" then
					table.insert(out, b)
				else
					table.insert(out, a)
				end
			end
		end
	end
	return out
end

-- Classify engine tables by the keys they carry. Returns modules, state,
-- gameplay globals and a list of ambiguity problems.
local function classifyCandidates(candidates: { any }): (any, any, any, { string })
	local modules: any = nil
	local state: any = nil
	local globalsRef: any = nil
	local problems: { string } = {}
	for _, v in candidates do
		if type(v) ~= "table" then
			continue
		end
		if type(rawget(v, "NetworkFunctions")) == "table" and type(rawget(v, "songIds")) == "table" then
			if modules == nil then
				modules = v
			elseif modules ~= v then
				table.insert(problems, "modules-table-ambiguous")
			end
		end
		if type(rawget(v, "loadedSong")) == "boolean" and type(rawget(v, "inSong")) == "boolean" then
			if state == nil then
				state = v
			elseif state ~= v then
				table.insert(problems, "state-table-ambiguous")
			end
		end
		if type(rawget(v, "parseChart")) == "function" and type(rawget(v, "UnspawnedNotes")) == "table" then
			if globalsRef == nil then
				globalsRef = v
			elseif globalsRef ~= v then
				table.insert(problems, "globals-table-ambiguous")
			end
		end
	end
	return modules, state, globalsRef, problems
end

local function findDataManager(): (any, any)
	if M._dataManager ~= nil and M._dataTable ~= nil then
		return M._dataManager, M._dataTable
	end
	if type(getgcFn) ~= "function" then
		return nil, nil
	end
	local okGc, gc = pcall(getgcFn, true)
	if not okGc or type(gc) ~= "table" then
		return nil, nil
	end
	local found: any = nil
	local foundData: any = nil
	for _, v in gc do
		if type(v) ~= "table" then
			continue
		end
		if type(rawget(v, "GetData")) ~= "function" or type(rawget(v, "SetData")) ~= "function" then
			continue
		end
		local okData, data = pcall(function()
			return v:GetData()
		end)
		if not okData or type(data) ~= "table" then
			continue
		end
		if type(rawget(data, "FakeOpponentInput")) ~= "boolean" then
			continue
		end
		if found == nil then
			found, foundData = v, data
		elseif found ~= v then
			return nil, nil
		end
	end
	if found ~= nil then
		M._dataManager, M._dataTable = found, foundData
	end
	return found, foundData
end

local function resolveLocators(): (any, string?)
	if M._refs ~= nil then
		return M._refs, nil
	end
	if type(game) ~= "userdata" and game == nil then
		return nil, "game unavailable"
	end
	local players = game:GetService("Players")
	local localPlayer = players.LocalPlayer
	if localPlayer == nil then
		return nil, "LocalPlayer unavailable"
	end
	local playerScripts = localPlayer:FindFirstChild("PlayerScripts")
	local client = playerScripts and playerScripts:FindFirstChild("Client")
	if client == nil then
		return nil, "PlayerScripts.Client unavailable"
	end
	if type(getsenvFn) ~= "function" then
		return nil, "getsenv unavailable"
	end
	local okEnv, env = pcall(getsenvFn, client)
	if not okEnv or type(env) ~= "table" then
		return nil, "getsenv(Client) failed: " .. tostring(env)
	end
	local loadSong = rawget(env, "loadSong")
	if type(loadSong) ~= "function" then
		return nil, "env.loadSong missing"
	end
	local modules, state, globalsRef, problems = classifyCandidates(upvalueValues(loadSong))
	if modules == nil or state == nil or globalsRef == nil then
		-- Fallback: same shape classification over the GC.
		if type(getgcFn) == "function" then
			local okGc, gc = pcall(getgcFn, true)
			if okGc and type(gc) == "table" then
				local list: { any } = {}
				for _, v in gc do
					table.insert(list, v)
				end
				local m2, s2, g2, p2 = classifyCandidates(list)
				modules = modules or m2
				state = state or s2
				globalsRef = globalsRef or g2
				for _, p in p2 do
					table.insert(problems, p)
				end
			end
		end
	end
	if #problems > 0 then
		return nil, "ambiguous locators: " .. table.concat(problems, ",")
	end
	if modules == nil then
		return nil, "modules table (NetworkFunctions+songIds) not found"
	end
	if state == nil then
		return nil, "state table (loadedSong+inSong) not found"
	end
	if globalsRef == nil then
		return nil, "gameplay globals (parseChart+UnspawnedNotes) not found"
	end
	local selectorModule = rawget(modules, "SongSelect")
	local selector = nil
	if type(selectorModule) == "table" then
		selector = rawget(selectorModule, "mainSS")
	end
	local dataManager, dataTable = findDataManager()
	local refs: any = {
		env = env,
		loadSong = loadSong,
		modules = modules,
		state = state,
		globals = globalsRef,
		selector = selector,
		selectorModule = selectorModule,
		networkFunctions = rawget(modules, "NetworkFunctions"),
		songIds = rawget(modules, "songIds"),
		dataManager = dataManager,
		dataTable = dataTable,
	}
	M._refs = refs
	return refs, nil
end

-- ---------------------------------------------------------------------------
-- Workspace files (executor-relative; no "Workspace/" prefix in game calls)
-- ---------------------------------------------------------------------------

local function joinPath(base: string, rel: string): string
	local r = rel:gsub("\\", "/")
	while string.sub(r, 1, 1) == "/" do
		r = string.sub(r, 2)
	end
	return base .. "/" .. r
end

local function isSafeRel(rel: any): boolean
	if type(rel) ~= "string" or rel == "" then
		return false
	end
	if string.sub(rel, 1, 1) == "/" or string.sub(rel, 1, 1) == "\\" then
		return false
	end
	if string.find(rel, ":", 1, true) or string.find(rel, "\\", 1, true) then
		return false
	end
	if string.match(rel, "^[%w%._/%-]+$") == nil then
		return false
	end
	for seg in string.gmatch(rel, "[^/]+") do
		if seg == ".." or seg == "." then
			return false
		end
	end
	if string.find(rel, "//", 1, true) ~= nil then
		return false
	end
	return true
end

local function readWorkspaceText(path: string): (boolean, string)
	if type(readfileFn) ~= "function" then
		return false, "readfile unavailable"
	end
	local ok, txt = pcall(readfileFn, path)
	if ok and type(txt) == "string" then
		return true, txt
	end
	return false, tostring(txt)
end

local function decodeJson(text: string): (boolean, any)
	local ok, decoded = pcall(function()
		return game:GetService("HttpService"):JSONDecode(text)
	end)
	if ok then
		return true, decoded
	end
	return false, decoded
end

local function loadManifest(basePath: string): (any, string?)
	if manifestCache ~= nil and manifestCache.basePath == basePath then
		return manifestCache.data, nil
	end
	local okRead, textOrErr = readWorkspaceText(joinPath(basePath, "manifest.json"))
	if not okRead then
		return nil, "manifest read failed (" .. joinPath(basePath, "manifest.json") .. "): " .. textOrErr
	end
	local okDec, decoded = decodeJson(textOrErr)
	if not okDec or type(decoded) ~= "table" then
		return nil, "manifest JSON decode failed: " .. tostring(decoded)
	end
	local songs = rawget(decoded, "songs")
	if rawget(decoded, "schema") ~= "pfn-mod/1" then
		return nil, "manifest schema must be pfn-mod/1"
	end
	if type(songs) ~= "table" or #songs == 0 then
		return nil, "manifest has no songs array"
	end
	manifestCache = { basePath = basePath, data = decoded }
	return decoded, nil
end

local function findSong(manifest: any, query: any): (any, any)
	local songs = rawget(manifest, "songs")
	if type(songs) ~= "table" then
		return nil, nil
	end
	local q = string.lower(tostring(query or ""))
	for i, song in ipairs(songs) do
		if type(song) == "table" then
			local id = string.lower(tostring(rawget(song, "id") or ""))
			local title = string.lower(tostring(rawget(song, "title") or ""))
			local sourceName = string.lower(tostring(rawget(song, "sourceName") or ""))
			if q == id or q == title or q == sourceName then
				local origId = rawget(song, "id") or rawget(song, "title") or rawget(song, "sourceName")
				local key = type(origId) == "string" and origId ~= "" and origId or ("song" .. tostring(i))
				return song, key
			end
		end
	end
	return nil, nil
end

local function findDifficultyEntry(song: any, query: any): any
	local diffs = rawget(song, "difficulties")
	if type(diffs) ~= "table" or #diffs == 0 then
		return nil
	end
	if query == nil or query == "" then
		return diffs[1]
	end
	local q = string.lower(tostring(query))
	for _, d in diffs do
		if type(d) == "table" then
			if
				string.lower(tostring(rawget(d, "id") or "")) == q
				or string.lower(tostring(rawget(d, "name") or "")) == q
			then
				return d
			end
		end
	end
	return nil
end

local function songIdOf(song: any, fallback: number): string
	local id = rawget(song, "id") or rawget(song, "title") or rawget(song, "sourceName")
	if type(id) == "string" and id ~= "" then
		return id
	end
	return "song" .. tostring(fallback)
end

-- Canonical difficulty key: reuse an existing Normal-like selector type when
-- present (native keys are server-defined), otherwise "Normal".
local function canonicalNormalKey(refs: any): string
	local selector = refs.selector
	if type(selector) == "table" then
		local diffs = rawget(selector, "difficulties")
		if type(diffs) == "table" then
			for k in pairs(diffs) do
				if type(k) == "string" and string.lower(k) == "normal" then
					return k
				end
			end
		end
	end
	return "Normal"
end

local function canonicalDiffName(refs: any, diffEntry: any): string
	local requested = tostring(rawget(diffEntry, "name") or rawget(diffEntry, "id") or "normal")
	if string.lower(requested) == "normal" then
		return canonicalNormalKey(refs)
	end
	return requested
end

local function ensureDifficultyType(refs: any, name: string): (boolean, string)
	local selector = refs.selector
	if type(selector) ~= "table" then
		return false, "selector unavailable"
	end
	local diffs = rawget(selector, "difficulties")
	if type(diffs) == "table" and rawget(diffs, name) ~= nil then
		return true, "existing"
	end
	local addDifficulty = selector.addDifficulty
	if type(addDifficulty) ~= "function" then
		return false, "selector.addDifficulty unavailable"
	end
	local ok, err = pcall(function()
		selector:addDifficulty({
			name = name,
			color = ColorSequence.new(Color3.fromRGB(140, 200, 255)),
			scale = Vector2.new(1, 1),
			order = 900,
		})
	end)
	if not ok then
		return false, tostring(err)
	end
	M._addedDifficulties[name] = true
	return true, "added"
end

local function buildRegistryEntry(refs: any, manifest: any): any
	local hasCountdown = type(rawget(manifest, "countdown")) == "table"
	local entry: any = {
		Songs = {},
		Metadata = {
			SkipCountdown = not hasCountdown,
			Countdown = hasCountdown and "PFNCountdown" or nil,
		},
		__pfnOwned = true,
	}
	local songs = rawget(manifest, "songs")
	for i, song in ipairs(songs) do
		if type(song) == "table" then
			local id = songIdOf(song, i)
			-- Afternight's preview lookup uses the selector/display name
			-- (title), while loadSong looks up the temporary Song folder
			-- name (our id). Alias the same tables under id/title/sourceName
			-- so both paths find the entry.
			local names: { string } = {}
			local function addName(v: any)
				if type(v) == "string" and v ~= "" and table.find(names, v) == nil then
					table.insert(names, v)
				end
			end
			addName(id)
			addName(rawget(song, "title"))
			addName(rawget(song, "sourceName"))

			local songEntry: any = {
				SkipCountdown = not hasCountdown,
				Countdown = hasCountdown and "PFNCountdown" or nil,
			}
			for _, name in ipairs(names) do
				if rawget(entry.Songs, name) == nil then
					rawset(entry.Songs, name, songEntry)
				end
			end

			local diffs = rawget(song, "difficulties")
			if type(diffs) == "table" then
				for _, d in diffs do
					if type(d) == "table" then
						local key = canonicalDiffName(refs, d)
						local diffEntry: any = {
							SkipCountdown = not hasCountdown,
							Countdown = hasCountdown and "PFNCountdown" or nil,
						}
						for _, name in ipairs(names) do
							local diffKey = name .. "-" .. key
							if rawget(entry.Songs, diffKey) == nil then
								rawset(entry.Songs, diffKey, diffEntry)
							end
						end
					end
				end
			end
		end
	end
	return entry
end

local function loadLocalContent(basePath: string, rel: any): any
	if not isSafeRel(rel) or type(getcustomassetFn) ~= "function" then
		return nil
	end
	local okUri, uri = pcall(getcustomassetFn, joinPath(basePath, rel))
	if not okUri or type(uri) ~= "string" or uri == "" then
		return nil
	end
	local okContent, content = pcall(function()
		return Content.fromUri(uri)
	end)
	if not okContent then
		return nil
	end
	local isContent = false
	pcall(function()
		isContent = typeof(content) == "Content"
	end)
	return isContent and content or nil
end

-- Custom 3D stage maps: index resolution and model loading. Everything here
-- fails soft: a missing map or cue never blocks the song itself.
local function siblingStageMapsPath(basePath: string): string
	local parent = string.match(basePath, "^(.*)/[^/]+$")
	if parent ~= nil and parent ~= "" then
		return parent .. "/StageMaps"
	end
	return "StageMaps"
end

local function loadStageIndex(stageMapsPath: string): any
	if stageIndexCache ~= nil and stageIndexCache.path == stageMapsPath then
		return stageIndexCache.data
	end
	local okRead, text = readWorkspaceText(joinPath(stageMapsPath, "index.json"))
	if not okRead then
		return nil
	end
	local okDec, decoded = decodeJson(text)
	if not okDec or type(decoded) ~= "table" then
		return nil
	end
	stageIndexCache = { path = stageMapsPath, data = decoded }
	return decoded
end

local function mapNameOk(value: any): string?
	if type(value) == "string" and string.match(value, "^[%w_%-]+$") ~= nil then
		return value
	end
	return nil
end

-- Resolves the opening room and any mid-song swaps from index.json. Entries
-- carrying pack/song/difficulty ids are matched exactly; older indexes fall
-- back to display names. Conflicting rows are rejected as ambiguous.
local function resolveStageMap(manifest: any, song: any, diffEntry: any, stageMapsPath: string): (string?, any, string?)
	local index = loadStageIndex(stageMapsPath)
	if index == nil then
		return nil, nil, "no-index"
	end
	local packId = string.lower(tostring(rawget(manifest, "id") or ""))
	local songId = string.lower(tostring(rawget(song, "id") or ""))
	local diffId = string.lower(tostring(rawget(diffEntry, "id") or ""))
	local exactIds = packId ~= "" and songId ~= "" and diffId ~= ""
	local packName = string.lower(tostring(rawget(manifest, "title") or ""))
	local songNames: { [string]: boolean } = {}
	for _, v in ipairs({ rawget(song, "title"), rawget(song, "id"), rawget(song, "sourceName") }) do
		if type(v) == "string" and v ~= "" then
			songNames[string.lower(v)] = true
		end
	end
	local diffNames: { [string]: boolean } = {}
	for _, v in ipairs({ rawget(diffEntry, "name"), rawget(diffEntry, "id") }) do
		if type(v) == "string" and v ~= "" then
			diffNames[string.lower(v)] = true
		end
	end
	local plans: { [string]: any } = {}
	for _, entry in ipairs(index) do
		if type(entry) ~= "table" then
			continue
		end
		local matched = false
		if exactIds and rawget(entry, "packId") ~= nil then
			matched = string.lower(tostring(rawget(entry, "packId"))) == packId
				and string.lower(tostring(rawget(entry, "songId"))) == songId
				and string.lower(tostring(rawget(entry, "difficultyId"))) == diffId
		else
			local ePack = string.lower(tostring(rawget(entry, "pack") or ""))
			local eSong = string.lower(tostring(rawget(entry, "song") or ""))
			local eDiff = string.lower(tostring(rawget(entry, "difficulty") or ""))
			matched = (packName == "" or ePack == packName) and songNames[eSong] and diffNames[eDiff]
		end
		if not matched then
			continue
		end
		local map = mapNameOk(rawget(entry, "map"))
		if map == nil then
			continue
		end
		local changes: { any } = {}
		local valid = true
		local rawChanges = rawget(entry, "changes")
		if type(rawChanges) == "table" then
			for _, change in ipairs(rawChanges) do
				local when = type(change) == "table" and tonumber(rawget(change, "time")) or nil
				local target = type(change) == "table" and mapNameOk(rawget(change, "map")) or nil
				if when == nil or target == nil then
					valid = false
					break
				end
				table.insert(changes, { t = when, map = target })
			end
		end
		if not valid then
			continue
		end
		table.sort(changes, function(a: any, b: any)
			return a.t < b.t
		end)
		local key = map
		for _, change in ipairs(changes) do
			key ..= string.format("|%.3f:%s", change.t, change.map)
		end
		if plans[key] == nil then
			plans[key] = { map = map, changes = changes }
		end
	end
	local only: any = nil
	local count = 0
	for _, plan in pairs(plans) do
		only = plan
		count += 1
	end
	if count == 1 then
		return only.map, only.changes, nil
	elseif count > 1 then
		return nil, nil, "ambiguous"
	end
	return nil, nil, "no-match"
end

local function resolveStageScene(diffEntry: any): any
	local scene = rawget(diffEntry, "scene")
	if type(scene) ~= "table" then
		return nil
	end
	local cues: { any } = {}
	local prerollMax = 0
	local rawCues = rawget(scene, "cues")
	if type(rawCues) == "table" then
		for _, cue in ipairs(rawCues) do
			if type(cue) == "table" then
				local kind = rawget(cue, "kind")
				local t0 = tonumber(rawget(cue, "time"))
				local t1 = tonumber(rawget(cue, "end"))
				if (kind == "image" or kind == "video") and t0 ~= nil and t1 ~= nil and t1 > t0 and isSafeRel(rawget(cue, "path")) then
					local preRoll = rawget(cue, "preRoll") == true
					local rect: any = nil
					local rawRect = rawget(cue, "rect")
					if type(rawRect) == "table" then
						local r1, r2, r3, r4 = tonumber(rawRect[1]), tonumber(rawRect[2]), tonumber(rawRect[3]), tonumber(rawRect[4])
						if r1 and r2 and r3 and r4 and r3 > 0 and r4 > 0 then
							rect = { r1, r2, r3, r4 }
						end
					end
					table.insert(cues, {
						t0 = t0,
						t1 = t1,
						kind = kind,
						path = rawget(cue, "path"),
						preRoll = preRoll,
						titleCard = rawget(cue, "titleCard") == true,
						loop = rawget(cue, "loop") == true,
						rate = tonumber(rawget(cue, "rate")) or 1,
						rect = rect,
						stretch = rawget(cue, "stretch") == true,
						opacity = tonumber(rawget(cue, "opacity")) or 1,
						fadeIn = tonumber(rawget(cue, "fadeIn")),
						fadeOut = tonumber(rawget(cue, "fadeOut")),
						ending = rawget(cue, "ending"),
					})
					if preRoll then
						prerollMax = math.max(prerollMax, t1 - t0)
					end
				end
			end
		end
	end
	table.sort(cues, function(a: any, b: any)
		return a.t0 < b.t0
	end)
	return { cues = cues, prerollMax = prerollMax }
end

local function resolveStageForPlay(modRecord: any, manifest: any, song: any, diffEntry: any): any
	local stageMapsPath = (modRecord ~= nil and modRecord.stageMapsPath) or siblingStageMapsPath(DEFAULT_BASE_PATH)
	local scene = resolveStageScene(diffEntry)
	local mapName, mapChanges, mapErr = resolveStageMap(manifest, song, diffEntry, stageMapsPath)
	return {
		stageMapsPath = stageMapsPath,
		mapName = mapName,
		changes = mapChanges or {},
		mapErr = mapErr,
		cues = scene ~= nil and scene.cues or {},
		prerollMax = scene ~= nil and scene.prerollMax or 0,
		hasScene = scene ~= nil,
	}
end

local function tryLoadObjects(fn: any, arg: any): any
	if type(fn) ~= "function" then
		return nil
	end
	local ok, res = pcall(fn, arg)
	if ok and type(res) == "table" and res[1] ~= nil then
		return res[1]
	end
	return nil
end

local function loadStageTemplate(mapName: string, stageMapsPath: string): any
	local cached = stageTemplateCache[mapName]
	if cached ~= nil then
		return cached
	end
	local path = joinPath(stageMapsPath, mapName .. ".rbxmx")
	local okRead, text = readWorkspaceText(path)
	if not okRead or #text > 250000 or string.sub(text, 1, 7) ~= "<roblox" then
		return nil
	end
	if type(getcustomassetFn) ~= "function" then
		return nil
	end
	local okUri, uri = pcall(getcustomassetFn, path)
	if not okUri or type(uri) ~= "string" or uri == "" then
		return nil
	end
	local model = tryLoadObjects(function(u: any)
		return game:GetObjects(u)
	end, uri)
	if model == nil then
		model = tryLoadObjects(getobjectsFn, uri)
	end
	if model == nil then
		model = tryLoadObjects(getobjectsFn, path)
	end
	if model == nil or not model:IsA("Model") then
		if model ~= nil then
			pcall(function()
				model:Destroy()
			end)
		end
		return nil
	end
	-- Backdrop decals reference Studio-local content; point them at the
	-- packaged PNG instead (pattern proven for countdown/icon assets).
	local decal = model:FindFirstChild("StageArt", true)
	if decal ~= nil and decal:IsA("Decal") then
		local tex = ""
		pcall(function()
			tex = decal.Texture
		end)
		if string.sub(tex, 1, 38) == "rbxasset://textures/PFNStageRehearsal/" then
			local okPng, pngUri = pcall(getcustomassetFn, joinPath(stageMapsPath, mapName .. ".png"))
			if okPng and type(pngUri) == "string" and pngUri ~= "" then
				pcall(function()
					decal.Texture = pngUri
				end)
			end
		end
	end
	local count = 0
	for _ in pairs(stageTemplateCache) do
		count += 1
	end
	if count >= 12 then
		table.clear(stageTemplateCache)
	end
	stageTemplateCache[mapName] = model
	return model
end

local function loadCategoryIcon(basePath: string, manifest: any): any
	return loadLocalContent(basePath, rawget(manifest, "icon"))
end

local function songIconRel(song: any, diffEntry: any): any
	local rel = diffEntry ~= nil and rawget(diffEntry, "iconPath") or nil
	if rel == nil and type(song) == "table" then
		rel = rawget(song, "iconPath")
	end
	return rel
end

local function loadSongIcon(basePath: string, song: any, diffEntry: any, fallback: any): any
	local content = loadLocalContent(basePath, songIconRel(song, diffEntry))
	return content or fallback
end

local function opponentIconMeta(basePath: string, song: any, diffEntry: any, botSide: string): any
	local rel = songIconRel(song, diffEntry)
	local content = loadLocalContent(basePath, rel)
	if content == nil then
		return nil
	end
	local w = tonumber(diffEntry ~= nil and rawget(diffEntry, "iconWidth") or rawget(song, "iconWidth")) or 150
	local h = tonumber(diffEntry ~= nil and rawget(diffEntry, "iconHeight") or rawget(song, "iconHeight")) or 150
	if w <= 0 then
		w = 150
	end
	if h <= 0 then
		h = 150
	end
	return {
		Asset = content,
		Size = Vector2.new(w, h),
		IconCount = 1,
		Facing = botSide == "L" and "L" or "R",
		FlipAutomatically = true,
	}
end

local function displayName(value: any, fallback: string): string
	local text = if type(value) == "string" then value:gsub("%s+", " "):match("^%s*(.-)%s*$") else nil
	return if text and text ~= "" then text else fallback
end

local function soloSongText(mod: string, song: string, difficulty: string, rich: boolean): string
	difficulty = displayName(difficulty, "Normal")
	if not rich then
		return `{mod} - {song} ({difficulty})`
	end
	local function color(text: string, hex: string): string
		local escaped = text:gsub("&", "&amp;"):gsub("<", "&lt;"):gsub(">", "&gt;")
		return `<font color="{hex}">{escaped}</font>`
	end
	local colors: { [string]: string } = { easy = "#A6F0AE", hard = "#FF958C" }
	local diffColor = colors[difficulty:lower()] or "#FFE094"
	return '<stroke color="#000000" joins="round" thickness="2" transparency="0.25">'
		.. color(mod, "#80C8FF")
		.. " - "
		.. color(song, "#80C8FF")
		.. " ("
		.. color(difficulty, diffColor)
		.. ")</stroke>"
end

local function soloStats(stage: Instance): Instance?
	local node: Instance? = stage
	for _, name in { "Internals", "Hologram", "Front", "Background", "Stats" } do
		node = if node then node:FindFirstChild(name) else nil
	end
	return node
end

local function restoreSoloBoard(ctx: any)
	ctx.refreshSolo = nil
	ctx.soloRigs = nil
	ctx.opponentThumb = nil
	for _, change in ctx.boardChanges or {} do
		-- A later match may already have replaced this label or portrait.
		if change.shown and change.object.Parent and change.object[change.key] == change.shown then
			change.object[change.key] = change.before
		end
	end
	ctx.boardChanges = nil
end

local function showSoloBoard(ctx: any, stats: Instance?)
	local rep = ctx.rep
	local title = stats and stats:FindFirstChild("Song")
	if not title or not title:IsA("TextLabel") then
		rep.soloBoard = "unavailable"
		return
	end
	local changes = ctx.boardChanges
	local change = changes.title
	if not change or change.object ~= title then
		change = {
			object = title,
			key = "Text",
			before = title.Text,
			shown = soloSongText(rep.modTitle, rep.songName, rep.difficulty, title.RichText),
		}
		changes.title = change
	end
	-- The lobby can repaint its original title during the countdown.
	if title.Text == change.before then
		title.Text = change.shown
	elseif title.Text ~= change.shown then
		rep.soloBoard = "replaced"
		return
	end
	rep.soloBoard = "shown"
	local side = stats and stats:FindFirstChild(if ctx.soloSide == "L" then "Right" else "Left")
	local image = side and side:FindFirstChild("User")
	if not image or not image:IsA("ImageLabel") then
		return
	end
	local portrait = changes.portrait
	if not portrait or portrait.object ~= image then
		portrait = { object = image, key = "Image", before = image.Image }
		changes.portrait = portrait
	end
	if ctx.opponentThumb and (image.Image == portrait.before or image.Image == portrait.shown) then
		if image.Image ~= ctx.opponentThumb then
			image.Image = ctx.opponentThumb
		end
		portrait.shown = ctx.opponentThumb
		rep.avatars.opponent.portrait = true
	end
end

local function avatarChoice(players: Players, value: any, kind: any): (string, number?)
	local text = displayName(tostring(value or ""), "")
	if text == "" or tonumber(text) == 0 then
		return "default", nil
	end
	if kind == "Username" then
		local ok, id = pcall(function()
			return players:GetUserIdFromNameAsync((text:gsub("^@", "")))
		end)
		return "Username", if ok then id else nil
	end
	local id = tonumber(text)
	if not id or not text:match("^%d+$") or id > 9007199254740991 then
		return "invalid", nil
	end
	if kind == "Outfit ID" then
		return "Outfit ID", id
	elseif kind == nil or kind == "" or kind == "User ID" then
		return "User ID", id
	end
	return "invalid", nil
end

local function hasClothing(rig: Model, expected: HumanoidDescription?): boolean
	local function isTexture(value: string): boolean
		return value ~= "" and value ~= "0" and value ~= "rbxassetid://0" and not value:match("[?&]id=0$")
	end
	local shirt = rig:FindFirstChildOfClass("Shirt")
	local pants = rig:FindFirstChildOfClass("Pants")
	local graphic = rig:FindFirstChildOfClass("ShirtGraphic")
	local top = shirt ~= nil and isTexture(shirt.ShirtTemplate)
	local bottom = pants ~= nil and isTexture(pants.PantsTemplate)
	local printShirt = graphic ~= nil and isTexture(graphic.Graphic)
	if not expected then
		return top or bottom or printShirt
	end
	if expected.Shirt > 0 or expected.Pants > 0 or expected.GraphicTShirt > 0 then
		return (expected.Shirt == 0 or top)
			and (expected.Pants == 0 or bottom)
			and (expected.GraphicTShirt == 0 or printShirt)
	end
	-- An empty accessory or an invisible animation prop can exist on a blank dummy.
	if #expected:GetAccessories(true) > 0 then
		for _, child in rig:GetChildren() do
			if child:IsA("Accessory") then
				local handle = child:FindFirstChild("Handle")
				if
					handle
					and handle:IsA("BasePart")
					and handle.Transparency < 1
					and handle.LocalTransparencyModifier < 1
				then
					return true
				end
			end
		end
		return false
	end
	return true
end

local function matchAppearance(description: HumanoidDescription?): HumanoidDescription?
	if
		description
		and (
			description.Shirt > 0
			or description.Pants > 0
			or description.GraphicTShirt > 0
			or #description:GetAccessories(true) > 0
		)
	then
		return description:Clone()
	end
	return nil
end

local function soloPlaying(ctx: any): boolean
	local globals = ctx.refs.globals
	local state = ctx.refs.state or globals
	return ctx.alive
		and ctx.phase == "playing"
		and state.inSong == true
		and globals.inSong ~= false
		and globals.getStage() == ctx.soloStage
end

local function charactersHidden(ctx: any): boolean
	local settings = ctx.refs.globals.Settings
	return (settings ~= nil and settings.HideCharacters == true)
		or (ctx.dataTable ~= nil and ctx.dataTable.HideCharacters == true)
end

local function dressSoloBot(ctx: any, job: any, role: string, value: any, kind: any)
	local result = job.result
	local players = game:GetService("Players")
	local globals = ctx.refs.globals
	local actor, base, rig = job.actor, job.base, job.rig
	local function activeRig(): boolean
		-- A lookup may finish after the slot changes while both models are still in Workspace.
		if job.slot ~= nil then
			local bots = globals.getCharacters(if ctx.soloSide == "L" then "R" else "L")
			if not bots or (bots[job.slot] or bots[tostring(job.slot)]) ~= actor then
				return false
			end
		elseif (if job.emote then globals.GFCharacter else globals.currentCharacter) ~= actor then
			return false
		end
		local active = actor:GetActiveCharacter()
		if not job.subRig then
			return actor ~= globals.currentCharacter and active == rig
		end
		local parent = actor.currentRig
		return parent ~= nil
			and parent.subRigs ~= nil
			and parent.subRigs[job.index] == job.subRig
			and job.subRig.rig == rig
			and active ~= nil
			and rig ~= active
			and rig:IsDescendantOf(active)
	end
	local humanoid = job.humanoid
	local function current(): boolean
		return ctx.soloRigs ~= nil
			and ctx.soloRigs[role] == job
			and soloPlaying(ctx)
			and globals.isSingleplayer == true
			and not charactersHidden(ctx)
			and actor.alive == true
			and not actor.hasPlayer
			and not actor.plrChar
			and not actor.player
			and actor.charModel == base
			and base:IsDescendantOf(workspace)
			and activeRig()
			and (rig == base or rig:IsDescendantOf(base))
			and not players:GetPlayerFromCharacter(base)
			and not players:GetPlayerFromCharacter(rig)
	end
	if not current() then
		result.status = "skipped"
		return
	end
	local rigData = job.subRig or actor.currentRig
	local appearance = rigData and rigData.descSettings
	if
		not humanoid
		or (rigData and rigData.rigType == "MeshRig")
		or (not job.subRig and actor.sideAttributes and actor.sideAttributes.NoDescription)
		or (appearance and appearance.NoDescription)
		or rig:FindFirstChildOfClass("AnimationController")
	then
		result.status = "custom-rig"
		return
	end
	local source, id = avatarChoice(players, value, kind)
	result.source = source
	local function showPortrait()
		if role == "opponent" and id and id > 0 then
			local thumb = if source == "Outfit ID" then "Outfit" else "AvatarHeadShot"
			ctx.opponentThumb = `rbxthumb://type={thumb}&id={id}&w=420&h=420`
			showSoloBoard(ctx, soloStats(ctx.soloStage))
		end
	end
	if not current() or humanoid.Parent ~= rig then
		result.status = "cancelled"
		return
	elseif hasClothing(rig, nil) then
		result.status = "already-dressed"
		showPortrait()
		return
	end
	-- A fallback outfit can be cached even when the player chose a username.
	local description = if source == "default" and not job.subRig
		then matchAppearance(actor.humanoidDescription)
		else nil
	if description then
		result.usedMatchDescription = true
	else
		if source == "default" then
			local choose = globals.getRandomFriend
			id = if type(choose) == "function" then choose() else nil
		end
		if not current() then
			result.status = "cancelled"
			return
		elseif not id or id <= 0 then
			result.status = "unresolved"
			return
		end
		result.status = "fetching"
		if source == "Outfit ID" then
			description = players:GetHumanoidDescriptionFromOutfitIdAsync(id)
		else
			description = players:GetHumanoidDescriptionFromUserIdAsync(id)
		end
	end
	if not description then
		result.status = "unresolved"
		return
	end
	if not current() or humanoid.Parent ~= rig then
		description:Destroy()
		result.status = "cancelled"
		return
	elseif hasClothing(rig, nil) then
		description:Destroy()
		result.status = "already-dressed"
		showPortrait()
		return
	end
	result.status = "applying"
	local ok, err = pcall(function()
		-- A blank rig can still cache a previously applied outfit.
		humanoid:ApplyDescriptionResetAsync(description, Enum.AssetTypeVerification.Always)
	end)
	local dressed = ok and hasClothing(rig, description)
	description:Destroy()
	if not current() or humanoid.Parent ~= rig then
		result.status = "cancelled"
	elseif not ok then
		result.status = "apply-failed"
		result.error = tostring(err)
	elseif not dressed then
		result.status = "clothing-missing"
	else
		result.status = "applied"
		showPortrait()
	end
end

local function presentSolo(ctx: any)
	local globals = ctx.refs.globals
	local rep = ctx.rep
	rep.avatars = {}
	if not soloPlaying(ctx) or (ctx.soloSide ~= "L" and ctx.soloSide ~= "R") then
		rep.soloBoard = "outside-solo"
		return
	end
	ctx.boardChanges = {}
	ctx.soloRigs = {}
	local settings = globals.Settings or {}
	local function setting(key: string): any
		local value = ctx.dataTable and ctx.dataTable[key]
		return if value ~= nil then value else settings[key]
	end
	local function schedule(actor: any, role: string, value: any, kind: any, slot: any?, index: number?)
		if not actor or (actor == globals.currentCharacter and not index) then
			ctx.soloRigs[role] = nil
			if not rep.avatars[role] or rep.avatars[role].status ~= "missing" then
				rep.avatars[role] = { status = "missing" }
			end
			return
		end
		local sub = index and actor.currentRig.subRigs[index]
		local base, rig = actor.charModel, if sub then sub.rig else actor:GetActiveCharacter()
		if not base or not rig or not rig:IsDescendantOf(workspace) then
			ctx.soloRigs[role] = nil
			rep.avatars[role] = { status = "waiting-for-rig" }
			return
		end
		local humanoid = rig:FindFirstChildOfClass("Humanoid")
		local prev = ctx.soloRigs[role]
		if
			prev
			and prev.actor == actor
			and prev.base == base
			and prev.rig == rig
			and prev.humanoid == humanoid
			and prev.result.status ~= "cancelled"
		then
			return
		end
		local result: any = { status = "loading" }
		local job = {
			actor = actor,
			base = base,
			rig = rig,
			humanoid = humanoid,
			slot = slot,
			emote = actor == globals.GFCharacter,
			subRig = sub,
			index = index,
			result = result,
		}
		ctx.soloRigs[role] = job
		rep.avatars[role] = result
		task.spawn(function()
			local ok, err = pcall(dressSoloBot, ctx, job, role, value, kind)
			if not ok then
				result.error = tostring(err)
				result.status = if result.status == "fetching" then "fetch-failed" else "unavailable"
			end
		end)
	end
	local function partners(actor: any, suffix: string)
		local parent = actor and actor.currentRig
		if not parent or not parent.subRigs then
			return
		end
		-- Duo and Trio use nested animation rigs, separate from the song's extra bot slots.
		local choices = parent.descSettings and parent.descSettings.extraIds
		for index, name in { "Duo", "Trio" } do
			local sub = parent.subRigs[index]
			if not sub or sub.parentRig ~= parent then
				continue
			end
			local key = name .. suffix
			local value, kind = setting(key .. "UserID"), setting(key .. "UserType")
			local choice = choices and choices[index]
			if type(choice) == "table" then
				value, kind = value or choice.id, kind or choice.type
			end
			if value ~= nil and (kind or tonumber(value) == 0 or value == "") then
				schedule(actor, key, value, kind, nil, index)
			end
		end
	end
	local botSide = if ctx.soloSide == "L" then "R" else "L"
	local function refresh()
		if not soloPlaying(ctx) then
			restoreSoloBoard(ctx)
			return
		end
		local stats = soloStats(ctx.soloStage)
		if globals.isSingleplayer ~= true then
			local mode = stats and stats:FindFirstChild("MultiLabel")
			local label = mode and mode:FindFirstChild("Label")
			if rep.soloStage.selectorSolo and label and label:IsA("TextLabel") and label.ContentText == "Solo" then
				showSoloBoard(ctx, stats)
				rep.avatars.opponent = { status = "missing" }
			else
				restoreSoloBoard(ctx)
				rep.soloBoard = "outside-solo"
			end
			return
		end
		showSoloBoard(ctx, stats)
		if rep.soloBoard == "replaced" then
			restoreSoloBoard(ctx)
			return
		end
		if charactersHidden(ctx) then
			table.clear(ctx.soloRigs)
			rep.avatars.hidden = true
			return
		end
		rep.avatars.hidden = nil
		local bots = globals.getCharacters(botSide) or {}
		schedule(bots[0] or bots["0"], "opponent", setting("BotUserID"), setting("BotUserType"), 0, nil)
		schedule(globals.GFCharacter, "emote", setting("EmoteUserID"), setting("EmoteUserType"), nil, nil)
		partners(globals.currentCharacter, "")
		partners(globals.GFCharacter, "Emote")
		local ids, kinds = setting("ExtraBotIDs"), setting("ExtraBotTypes")
		for slot, actor in bots do
			local key = tostring(slot)
			if key ~= "0" and ids and kinds then
				local id, kind = ids[key] or ids[slot], kinds[key] or kinds[slot]
				if id ~= nil and kind ~= nil then
					schedule(actor, "extra" .. key, id, kind, slot, nil)
				end
			end
		end
	end
	ctx.refreshSolo = refresh
	refresh()
end

-- ---------------------------------------------------------------------------
-- Local-only guards
-- ---------------------------------------------------------------------------

local guard: any = {
	installed = false,
	active = false,
	orig = nil,
	wrapper = nil,
	blocked = 0,
	samples = {},
}

local function guardIsGameRemote(self: any): boolean
	local className: any = nil
	pcall(function()
		className = self.ClassName
	end)
	return className == "RemoteEvent" or className == "UnreliableRemoteEvent" or className == "RemoteFunction"
end

local function guardRecord(self: any, method: string)
	guard.blocked += 1
	if #guard.samples < 50 then
		local nm: any = "?"
		local cn: any = "?"
		pcall(function()
			nm = self.Name
		end)
		pcall(function()
			cn = self.ClassName
		end)
		table.insert(guard.samples, { name = tostring(nm), class = tostring(cn), method = method })
	end
end

local function installGuard(): boolean
	if guard.installed then
		return guard.wrapper ~= nil and guard.orig ~= nil
	end
	if
		type(hookmetamethodFn) ~= "function"
		or type(getnamecallmethodFn) ~= "function"
		or type(getrawmetatableFn) ~= "function"
		or type(newcclosureFn) ~= "function"
	then
		return false
	end
	local origFn: any = nil
	local luaWrapper = function(self: any, ...)
		if guard.active and guardIsGameRemote(self) then
			local method: any = nil
			pcall(function()
				method = getnamecallmethodFn()
			end)
			if method == "FireServer" or method == "InvokeServer" then
				guardRecord(self, tostring(method))
				return nil
			end
		end
		return origFn(self, ...)
	end
	local okClosure, wrapped = pcall(newcclosureFn, luaWrapper)
	if not okClosure or type(wrapped) ~= "function" then
		return false
	end
	local ok, ret = pcall(hookmetamethodFn, game, "__namecall", wrapped)
	if not ok then
		return false
	end
	origFn = ret
	guard.orig = ret
	guard.wrapper = wrapped
	guard.installed = true
	-- hookmetamethod must return the original to forward safely; without it
	-- the pass-through cannot work, so report install failure loudly.
	if type(origFn) ~= "function" then
		guard.installError = "hookmetamethod did not return the original __namecall"
		guard.active = true
		return false
	end
	return true
end

local function restoreGuard(): boolean
	if not guard.installed then
		guard.active = false
		return true
	end
	if
		type(guard.orig) ~= "function"
		or type(guard.wrapper) ~= "function"
		or type(hookmetamethodFn) ~= "function"
		or type(getrawmetatableFn) ~= "function"
	then
		return false
	end
	local okMeta, mt = pcall(getrawmetatableFn, game)
	if not okMeta or type(mt) ~= "table" or rawget(mt, "__namecall") ~= guard.wrapper then
		return false
	end
	guard.active = false
	local ok = pcall(hookmetamethodFn, game, "__namecall", guard.orig)
	local okCurrent, current = pcall(function()
		local restoredMt = getrawmetatableFn(game)
		return type(restoredMt) == "table" and rawget(restoredMt, "__namecall") or nil
	end)
	if ok and okCurrent and current == guard.orig then
		guard.installed = false
		guard.orig = nil
		guard.wrapper = nil
	else
		local stillOurs = false
		pcall(function()
			local currentMt = getrawmetatableFn(game)
			stillOurs = type(currentMt) == "table" and rawget(currentMt, "__namecall") == guard.wrapper
		end)
		guard.active = stillOurs
	end
	return not guard.installed
end

local firePatch: any = {
	installed = false,
	wrapped = nil,
	orig = nil,
	networkFunctions = nil,
	swallowedPick = 0,
	localPlay = 0,
	blockedDuringRun = 0,
	samples = {},
}

local startLocalPlay: any = nil

local function installFirePatch(refs: any): boolean
	if firePatch.installed then
		return true
	end
	local nf = refs.networkFunctions
	if type(nf) ~= "table" then
		return false
	end
	local orig = rawget(nf, "fireServer")
	if type(orig) ~= "function" then
		return false
	end
	local function isInstalledMod(name: any): boolean
		local mods = M._installedMods
		return type(mods) == "table" and type(name) == "string" and mods[name] ~= nil
	end
	local wrapped = function(tag: any, ...)
		if activeCtx ~= nil then
			firePatch.blockedDuringRun += 1
			if #firePatch.samples < 50 then
				table.insert(firePatch.samples, tostring(tag))
			end
			return nil
		end
		if tag == "PickSong" then
			local a1 = select(1, ...)
			if isInstalledMod(a1) then
				firePatch.swallowedPick += 1
				return nil
			end
		end
		if tag == "Play" then
			local a1, a2, a3, a4 = select(1, ...), select(2, ...), select(3, ...), select(4, ...)
			if isInstalledMod(a1) then
				firePatch.localPlay += 1
				task.spawn(function()
					startLocalPlay(a1, a2, a3, a4)
				end)
				return nil
			end
		end
		return orig(tag, ...)
	end
	rawset(nf, "fireServer", wrapped)
	firePatch.installed = true
	firePatch.wrapped = wrapped
	firePatch.orig = orig
	firePatch.networkFunctions = nf
	return rawget(nf, "fireServer") == wrapped
end

local function restoreFirePatch(): boolean
	if not firePatch.installed then
		return true
	end
	local nf = firePatch.networkFunctions
	if type(nf) ~= "table" then
		return false
	end
	if rawget(nf, "fireServer") == firePatch.wrapped then
		rawset(nf, "fireServer", firePatch.orig)
	end
	local restored = rawget(nf, "fireServer") == firePatch.orig
	if restored then
		firePatch.installed = false
		firePatch.wrapped = nil
		firePatch.orig = nil
		firePatch.networkFunctions = nil
	end
	return restored
end

-- ---------------------------------------------------------------------------
-- Preflight (read-only)
-- ---------------------------------------------------------------------------

local function preflightImpl(basePath: string, modName: string, allowSongSelect: boolean?): (boolean, any)
	local rep: any = { ok = false, stage = "preflight", gates = {}, errors = {}, pools = {} }
	local function gate(name: string, ok: boolean, extra: any): boolean
		rep.gates[name] = ok and "pass" or ("FAIL:" .. tostring(extra or ""))
		if not ok then
			table.insert(rep.errors, name .. (extra ~= nil and (": " .. tostring(extra)) or ""))
			rep.stage = "aborted-preflight"
		end
		return ok
	end

	gate("place", game.PlaceId == EXPECTED_PLACE_ID, game.PlaceId)
	local missingApis: { string } = {}
	local apiChecks: { [string]: any } = {
		readfile = readfileFn,
		getcustomasset = getcustomassetFn,
		hookmetamethod = hookmetamethodFn,
		getnamecallmethod = getnamecallmethodFn,
		getrawmetatable = getrawmetatableFn,
		newcclosure = newcclosureFn,
		getgc = getgcFn,
		getsenv = getsenvFn,
		getthreadidentity = getthreadidentityFn,
		setthreadidentity = setthreadidentityFn,
	}
	for name, fn in pairs(apiChecks) do
		if type(fn) ~= "function" then
			table.insert(missingApis, name)
		end
	end
	gate("executor-apis", #missingApis == 0, table.concat(missingApis, ","))
	gate("not-playing", activeCtx == nil, activeCtx ~= nil and "our play is active; stop it first" or nil)
	gate(
		"previous-cleanup",
		M._reexecCleanup == nil or rawget(M._reexecCleanup, "ok") == true,
		M._reexecCleanup ~= nil and rawget(M._reexecCleanup, "stage") or nil
	)

	local refs, resolveErr = resolveLocators()
	if not gate("locators", refs ~= nil, resolveErr) then
		rep.ok = false
		return false, rep
	end

	local env = refs.env
	local globalsRef = refs.globals
	local state = refs.state
	local modules = refs.modules
	gate("env-loadSong", type(rawget(env, "loadSong")) == "function")
	gate("env-parseChart", type(rawget(env, "parseChart")) == "function")
	gate("env-abruptGameEnd", type(rawget(env, "abruptGameEnd")) == "function")
	gate("env-enterLoadingState", type(rawget(env, "enterLoadingState")) == "function")
	gate("env-leaveLoadingState", type(rawget(env, "leaveLoadingState")) == "function")
	local endSongFn = rawget(globalsRef, "endSong") or rawget(env, "endSong")
	gate("endSong-available", type(endSongFn) == "function")

	local selector = refs.selector
	gate("selector-mainSS", type(selector) == "table")
	if type(selector) == "table" then
		gate("selector-addCategory", type(selector.addCategory) == "function")
		gate("selector-addDifficulty", type(selector.addDifficulty) == "function")
	end
	local nf = refs.networkFunctions
	local listeners = type(nf) == "table" and rawget(nf, "remoteListen") or nil
	gate("start-listener", type(listeners) == "table" and type(rawget(listeners, "Start")) == "function")

	gate("idle-loadedSong", rawget(state, "loadedSong") == false, rawget(state, "loadedSong"))
	gate("idle-inSong", rawget(state, "inSong") == false, rawget(state, "inSong"))
	local inSongSelect = rawget(state, "inSongSelect")
	local songSelectAllowed = inSongSelect == false or (allowSongSelect == true and inSongSelect == true)
	gate("idle-inSongSelect", songSelectAllowed, inSongSelect)
	rep.state = {
		inSong = rawget(state, "inSong"),
		loadedSong = rawget(state, "loadedSong"),
		inSongSelect = rawget(state, "inSongSelect"),
	}
	gate(
		"stageRemote-nil",
		type(nf) == "table" and rawget(nf, "stageRemote") == nil,
		type(nf) == "table" and tostring(rawget(nf, "stageRemote")) or "no NetworkFunctions"
	)

	local poolsOk = true
	for _, name in ipairs({ "Notes", "UnspawnedNotes", "Strums", "Strumlines" }) do
		local pool = rawget(globalsRef, name)
		local n = countKeys(pool)
		rep.pools[name] = n
		if type(pool) ~= "table" or n ~= 0 then
			poolsOk = false
		end
	end
	gate("pools-empty", poolsOk, "see pools")

	local songPlayer = rawget(globalsRef, "songPlayer")
	if type(songPlayer) == "table" then
		local paused = rawget(songPlayer, "paused")
		local pathCount = countKeys(rawget(songPlayer, "paths"))
		local audioCount = countKeys(rawget(songPlayer, "audios"))
		rep.songPlayer = { paused = paused, paths = pathCount, audios = audioCount }
		gate(
			"songPlayer-idle",
			paused == true and pathCount == 0 and audioCount == 0,
			"paused=" .. tostring(paused) .. ",paths=" .. tostring(pathCount) .. ",audios=" .. tostring(audioCount)
		)
	else
		gate("songPlayer-idle", false, "globals.songPlayer missing")
	end

	local dm, dataTable = refs.dataManager, refs.dataTable
	gate("dataManager", type(dm) == "table" and type(dataTable) == "table")
	if type(dataTable) == "table" then
		local keysOk = type(rawget(dataTable, "FakeOpponentInput")) == "boolean"
			and type(rawget(dataTable, "AutomaticBotplay")) == "boolean"
			and type(rawget(dataTable, "MedalAutoclip")) == "boolean"
			and type(rawget(dataTable, "DisableOpponentStrums")) == "boolean"
			and type(rawget(dataTable, "SVChanges")) == "boolean"
		gate("settings-keys", keysOk)
	end

	local songIds = refs.songIds
	local slot = type(songIds) == "table" and rawget(songIds, modName) or nil
	local slotOk = slot == nil or (type(slot) == "table" and rawget(slot, "__pfnOwned") == true)
	gate("registry-slot-free", slotOk, slot ~= nil and "foreign entry present" or nil)

	local catOk = true
	if type(selector) == "table" then
		local categories = rawget(selector, "categories")
		if type(categories) == "table" then
			for _, cat in ipairs(categories) do
				if type(cat) == "table" and rawget(cat, "name") == modName then
					local mods = M._installedMods
					local installed = type(mods) == "table" and mods[modName] or nil
					if installed == nil or installed.category ~= cat then
						catOk = false
					end
				end
			end
		end
	end
	gate("category-slot-free", catOk, "foreign category present")

	local manifest, manifestErr = loadManifest(basePath)
	gate("manifest", manifest ~= nil, manifestErr)
	if manifest ~= nil then
		rep.songCount = #rawget(manifest, "songs")
	end

	rep.ok = #rep.errors == 0
	if rep.ok then
		rep.stage = "ready"
	end
	return rep.ok, rep
end

-- ---------------------------------------------------------------------------
-- Timeline: imported events + opponent-hit health approximation
-- ---------------------------------------------------------------------------

local function extractTimeline(decoded: any): (any, any)
	local items: any = {}
	local seq = 0
	local info: any = { opponentNotes = 0, playerNotes = 0, invalidLanes = 0, events = 0 }
	local pfnEvents = rawget(decoded, "pfnEvents")
	if type(pfnEvents) == "table" then
		for _, ev in ipairs(pfnEvents) do
			if type(ev) == "table" then
				seq += 1
				info.events += 1
				table.insert(items, {
					time = tonumber(rawget(ev, "time")) or 0,
					seq = seq,
					kind = "event",
					name = tostring(rawget(ev, "name") or ""),
					params = rawget(ev, "params") or {},
				})
			end
		end
	end
	local song = rawget(decoded, "song")
	local sections = type(song) == "table" and rawget(song, "notes") or nil
	if type(sections) == "table" then
		for _, section in ipairs(sections) do
			if type(section) == "table" then
				local mustHit = rawget(section, "mustHitSection") == true
				local rows = rawget(section, "sectionNotes")
				if type(rows) == "table" then
					for _, row in ipairs(rows) do
						if type(row) == "table" then
							local t = tonumber(row[1])
							local lane = tonumber(row[2])
							if t ~= nil and lane ~= nil then
								local isOpponent = (not mustHit and lane >= 0 and lane <= 3)
									or (mustHit and lane >= 4 and lane <= 7)
								local isPlayer = (not mustHit and lane >= 4 and lane <= 7)
									or (mustHit and lane >= 0 and lane <= 3)
								if isOpponent then
									seq += 1
									info.opponentNotes += 1
									table.insert(items, { time = t, seq = seq, kind = "oppHit" })
								elseif isPlayer then
									info.playerNotes += 1
								else
									info.invalidLanes += 1
								end
							end
						end
					end
				end
			end
		end
	end
	table.sort(items, function(a: any, b: any): boolean
		if a.time ~= b.time then
			return a.time < b.time
		end
		return a.seq < b.seq
	end)
	return items, info
end

local function opponentIsSans(song: any, diffEntry: any): boolean
	local function isSans(v: any): boolean
		return type(v) == "string" and string.lower(v) == "sans"
	end
	if isSans(rawget(diffEntry, "icon")) or isSans(rawget(song, "icon")) then
		return true
	end
	local chars = rawget(diffEntry, "sourceChars")
	if type(chars) == "table" then
		for _, side in ipairs(chars) do
			if type(side) == "table" and rawget(side, "side") == "L" then
				local list = rawget(side, "characters")
				if type(list) == "table" and isSans(list[1]) then
					return true
				end
			end
		end
	end
	local lines = rawget(diffEntry, "sourceStrumLines")
	if type(lines) == "table" and type(lines[1]) == "table" then
		local list = rawget(lines[1], "characters")
		if type(list) == "table" and isSans(list[1]) then
			return true
		end
	end
	return false
end

local function nowMs(ctx: any): number
	local refs = ctx.refs
	local conductor = rawget(refs.modules, "Conductor")
	if type(conductor) == "table" then
		local v = rawget(conductor, "SongPosition")
		if type(v) == "number" then
			return v
		end
	end
	local sp = rawget(refs.globals, "songPlayer")
	if type(sp) == "table" then
		local v = rawget(sp, "timePosition")
		if type(v) == "number" then
			return v * 1000
		end
	end
	local gte = rawget(refs.globals, "getTimeElapsed")
	if type(gte) == "function" then
		local ok, v = pcall(gte)
		if ok and type(v) == "number" then
			return v * 1000
		end
	end
	return -1
end

local function triggerImportedEvent(ctx: any, mappedName: string, params: any): boolean
	local globalsRef = ctx.refs.globals
	local trigger = rawget(globalsRef, "triggerEvent")
	if type(trigger) ~= "function" then
		local em = rawget(globalsRef, "EventManager")
		if type(em) == "table" then
			trigger = rawget(em, "callEvent")
		end
	end
	if type(trigger) ~= "function" then
		return false
	end
	local ok = pcall(trigger, mappedName, params)
	return ok
end

local function getEventOverlay(ctx: any): any
	if ctx.overlayGui ~= nil and ctx.overlayGui.Parent ~= nil then
		return ctx.overlayGui
	end
	local localPlayer = game:GetService("Players").LocalPlayer
	if localPlayer == nil then
		return nil
	end
	local gui = Instance.new("ScreenGui")
	gui.Name = "PFNEvents"
	gui.ResetOnSpawn = false
	gui.DisplayOrder = 90
	gui.Parent = localPlayer.PlayerGui
	ctx.overlayGui = gui
	return gui
end

-- Custom stage presentation: clone the resolved map beside the native solo
-- stage (never inside workspace.Stages, so MapService/StageZones never see
-- it), hide only the lobby booth meshes, and drive cinematic cues from the
-- song clock. Every failure path leaves the native stage untouched.
local function restoreStageBackground(ctx: any)
	for _, change in ctx.stageBgChanges or {} do
		if change.obj.Parent ~= nil and change.obj.Transparency == 1 then
			change.obj.Transparency = change.before
		end
	end
	ctx.stageBgChanges = nil
	for _, change in ctx.stageGuiChanges or {} do
		if change.obj.Parent ~= nil then
			change.obj.Enabled = change.before
		end
	end
	ctx.stageGuiChanges = nil
end

local function hideStageCues(ctx: any)
	ctx.cuesHidden = true
	for _, rec in ctx.stageCueObjects or {} do
		pcall(function()
			rec.obj.Visible = false
			if rec.obj:IsA("VideoFrame") and rec.obj.Playing then
				rec.obj:Pause()
			end
		end)
	end
end

-- Builds one room instance beside the native solo stage: collision off, same
-- pivot/scale/lights, parented under PFNCustomSongsStage (never Stages).
local function buildStageModel(ctx: any, mapName: string): any
	local info = ctx.stageSceneInfo
	local template = loadStageTemplate(mapName, info.stageMapsPath)
	if template == nil then
		return nil, "stage model unavailable: " .. mapName
	end
	local clone = template:Clone()
	for _, d in ipairs(clone:GetDescendants()) do
		if d:IsA("BasePart") then
			d.CanCollide = false
			d.CanQuery = false
			d.CanTouch = false
			d.CastShadow = false
			-- Generic no-art rooms ship pure-black scenery; lift it to a
			-- readable dark grey instead of a black slab.
			if d.Color == Color3.new(0, 0, 0) then
				d.Color = Color3.fromRGB(70, 70, 78)
			end
		end
	end
	local folder = ctx.stageFolder
	if folder == nil or folder.Parent == nil then
		folder = workspace:FindFirstChild("PFNCustomSongsStage")
		if folder == nil then
			folder = Instance.new("Folder")
			folder.Name = "PFNCustomSongsStage"
			folder.Parent = workspace
			ctx.stageFolderCreated = true
		end
		ctx.stageFolder = folder
	end
	clone.Parent = folder
	local stage = ctx.soloStage
	local pivot = stage:GetPivot()
	local spot = ctx.soloSpotInstance
	if spot == nil or not spot:IsA("BasePart") then
		local spots = stage:FindFirstChild("Spots")
		spot = spots and spots:FindFirstChild("BF") or nil
	end
	-- Rigs pivot about 3 studs above their feet, so the floor top sits below spot centre.
	local floorY = if spot then spot.Position.Y + spot.Size.Y / 2 - 3.2 else pivot.Position.Y
	local dir = Vector3.new(0, 0, 1)
	local cameras = stage:FindFirstChild("Cameras")
	local camPart = cameras and cameras:FindFirstChild("Camera") or nil
	if camPart ~= nil then
		local dx = camPart.Position.X - pivot.Position.X
		local dz = camPart.Position.Z - pivot.Position.Z
		if dx * dx + dz * dz > 0.01 then
			dir = Vector3.new(dx, 0, dz).Unit
		end
	end
	local rot = CFrame.lookAt(Vector3.zero, dir) * CFrame.Angles(0, math.pi, 0)
	clone:PivotTo(CFrame.new(pivot.Position.X, floorY, pivot.Position.Z) * rot)
	clone:ScaleTo(1.5)
	local floor = clone:FindFirstChild("Floor", true)
	if floor ~= nil and floor:IsA("BasePart") then
		for _, lx in ipairs({ -8, 8 }) do
			local att = Instance.new("Attachment")
			att.Name = "PFNStageLight"
			att.Position = Vector3.new(lx, 7, 3)
			att.Parent = floor
			local lamp = Instance.new("PointLight")
			lamp.Name = "PFNStageLight"
			lamp.Brightness = 0.35
			lamp.Range = 22
			lamp.Color = Color3.fromRGB(214, 204, 188)
			lamp.Shadows = false
			lamp.Parent = att
		end
	end
	return clone
end

-- Swaps the active room for a later (or earlier, when seeking) map. The old
-- clone is only removed after the replacement is mounted.
local function switchStageMap(ctx: any, mapName: string): boolean
	if ctx.stageModel == nil or ctx.stageMapName == mapName or ctx.cuesHidden then
		return false
	end
	local ok, clone = pcall(buildStageModel, ctx, mapName)
	if not ok or typeof(clone) ~= "Instance" then
		ctx.stageSwitchErr = tostring(clone)
		local sc = ctx.rep.stageScene
		if type(sc) == "table" then
			sc.switchError = tostring(clone)
			sc.switchAttempt = mapName
		end
		return false
	end
	local old = ctx.stageModel
	ctx.stageModel = clone
	ctx.stageMapName = mapName
	if old ~= nil then
		pcall(function()
			old:Destroy()
		end)
	end
	local sc = ctx.rep.stageScene
	if type(sc) == "table" then
		sc.switches = (sc.switches or 0) + 1
		sc.map = mapName
	end
	return true
end

local function syncStageCues(ctx: any, rawMs: number)
	local info = ctx.stageSceneInfo
	local t = rawMs
	if t < 0 then
		local wall = (os.clock() - (ctx.stageClock0 or os.clock())) * 1000
		t = math.max(t, -(info.prerollMax or 0) + wall)
	end
	if ctx.stageModel ~= nil and type(info.changes) == "table" and #info.changes > 0 then
		local want = info.mapName
		for _, change in ipairs(info.changes) do
			if t >= change.t then
				want = change.map
			end
		end
		if want ~= ctx.stageMapName then
			switchStageMap(ctx, want)
		end
	end
	local objs = ctx.stageCueObjects
	if objs == nil then
		return
	end
	local playing = ctx.phase == "playing" or ctx.phase == "finishing" or ctx.phase == "preparing"
	for _, rec in ipairs(objs) do
		local cue = rec.cue
		local obj = rec.obj
		local start = if cue.preRoll then -(info.prerollMax or 0) + cue.t0 else cue.t0
		local stop = if cue.preRoll then -(info.prerollMax or 0) + cue.t1 else cue.t1
		local active = playing and not ctx.cuesHidden and t >= start and t < stop
		obj.Visible = active
		if cue.kind == "video" then
			if active and not obj.IsLoaded and not rec.failedCounted and (t - start) > 2000 then
				-- Live-client custom assets cannot load MP4s; count once.
				rec.failedCounted = true
				local sc = ctx.rep.stageScene
				if type(sc) == "table" and (sc.cuesFailed == nil or type(sc.cuesFailed) == "number") then
					sc.cuesFailed = (sc.cuesFailed or 0) + 1
				end
			end
			if active and obj.IsLoaded then
				local pos = (t - start) / 1000 * cue.rate
				if cue.loop and obj.TimeLength > 0 then
					pos %= obj.TimeLength
				end
				if math.abs(obj.TimePosition - pos) > 0.13 then
					obj.TimePosition = pos
				end
				if not obj.Playing then
					obj:Play()
				end
			elseif obj.Playing then
				obj:Pause()
			end
		elseif cue.titleCard and active then
			local fadeIn = math.clamp((t - start) / 1000, 0, 1)
			local fadeOut = math.clamp((stop - t) / 1000, 0, 1)
			obj.ImageTransparency = 1 - math.min(fadeIn, fadeOut)
		end
	end
end

local function createStageCues(ctx: any): number
	local gui = getEventOverlay(ctx)
	if gui == nil then
		return #ctx.stageSceneInfo.cues
	end
	local container = Instance.new("Frame")
	container.Name = "StageCues"
	container.Size = UDim2.fromScale(1, 1)
	container.BackgroundTransparency = 1
	container.ZIndex = 1
	container.Parent = gui
	ctx.cueContainer = container
	local failed = 0
	local objs: { any } = {}
	for _, cue in ipairs(ctx.stageSceneInfo.cues) do
		local ok, obj = pcall(function()
			local content = loadLocalContent(ctx.basePath, cue.path)
			if content == nil then
				return nil
			end
			if cue.kind == "video" then
				local v = Instance.new("VideoFrame")
				v.Name = "StageCueVideo"
				v.Size = UDim2.fromScale(1, 1)
				v.BackgroundTransparency = 1
				v.ZIndex = 2
				v.VideoContent = content
				v.Volume = if cue.preRoll then 0.48 else 0
				v.Looped = cue.loop
				v.Visible = false
				v.Parent = container
				return v
			end
			local im = Instance.new("ImageLabel")
			im.Name = "StageCueImage"
			im.BackgroundTransparency = 1
			im.ZIndex = 2
			im.ImageContent = content
			im.ImageTransparency = 1 - math.clamp(cue.opacity or 1, 0, 1)
			local rect = cue.rect
			if type(rect) == "table" then
				im.AnchorPoint = Vector2.new(0, 0)
				im.Position = UDim2.fromScale(rect[1], rect[2])
				im.Size = UDim2.fromScale(rect[3], rect[4])
				im.ScaleType = Enum.ScaleType.Fit
			else
				im.AnchorPoint = Vector2.new(0.5, 0.5)
				im.Position = UDim2.fromScale(0.5, 0.5)
				im.Size = UDim2.fromScale(1, 1)
				im.ScaleType = if cue.stretch then Enum.ScaleType.Stretch else Enum.ScaleType.Fit
			end
			im.Visible = false
			im.Parent = container
			return im
		end)
		if ok and obj ~= nil then
			table.insert(objs, { cue = cue, obj = obj })
		else
			failed += 1
		end
	end
	ctx.stageCueObjects = objs
	return failed
end

-- Mirrors MapService:CreateStage, which parks the lobby Map/Shop models
-- (Parent=nil) for the whole song and restores them in Destroy. We park only
-- those two roots — no terrain clear, no camera/stage takeover.
local function parkLobby(ctx: any): number
	ctx.parkedLobby = {}
	for _, name in ipairs({ "Map", "Shop" }) do
		local inst = workspace:FindFirstChild(name)
		if inst ~= nil and inst.Parent == workspace then
			inst.Parent = nil
			table.insert(ctx.parkedLobby, inst)
		end
	end
	return #ctx.parkedLobby
end

local function restoreLobbyPark(ctx: any)
	for _, inst in ctx.parkedLobby or {} do
		if inst.Parent == nil then
			inst.Parent = workspace
		end
	end
	ctx.parkedLobby = nil
end

local function presentCustomStage(ctx: any): boolean
	local rep = ctx.rep
	local info = ctx.stageSceneInfo
	if info == nil then
		rep.stageScene = { present = false, err = "no-scene-info" }
		return false
	end
	if info.mapName == nil then
		rep.stageScene = { present = false, err = info.mapErr or "no-map", cuesTotal = #info.cues }
		return false
	end
	local clone: any = nil
	local ok, err = xpcall(function()
		local built, buildErr = buildStageModel(ctx, info.mapName)
		if built == nil then
			error(buildErr or ("stage model unavailable: " .. info.mapName))
		end
		clone = built
		local stage = ctx.soloStage
		ctx.stageModel = clone
		ctx.stageMapName = info.mapName
		ctx.stageBgChanges = {}
		ctx.stageGuiChanges = {}
		local internals = stage:FindFirstChild("Internals")
		if internals ~= nil then
			for _, name in ipairs({ "Speaker", "Speaker_Outline", "Bolts" }) do
				local mesh = internals:FindFirstChild(name)
				if mesh ~= nil and mesh:IsA("BasePart") then
					table.insert(ctx.stageBgChanges, { obj = mesh, before = mesh.Transparency })
					mesh.Transparency = 1
				end
			end
			-- The hologram screen (with the lobby board) would float in the
			-- middle of the custom room; hide it for the run and restore after.
			local hologram = internals:FindFirstChild("Hologram")
			if hologram ~= nil and hologram:IsA("BasePart") then
				table.insert(ctx.stageBgChanges, {
					obj = hologram,
					before = if ctx.hologramBefore ~= nil then ctx.hologramBefore else hologram.Transparency,
				})
				hologram.Transparency = 1
			end
			if hologram ~= nil then
				for _, d in ipairs(hologram:GetDescendants()) do
					if d:IsA("SurfaceGui") and d.Enabled then
						table.insert(ctx.stageGuiChanges, { obj = d, before = d.Enabled })
						d.Enabled = false
					end
				end
			end
		end
		-- The lobby spot sits in a gap between slabs. A hidden solid deck keeps
		-- the character out of the void while a room plays and after it ends.
		local deck = workspace:FindFirstChild("PFNCustomSongsDeck")
		if deck == nil then
			local deckSpot: any = ctx.soloSpotInstance
			if deckSpot == nil or not deckSpot:IsA("BasePart") then
				local spots = stage:FindFirstChild("Spots")
				deckSpot = spots and spots:FindFirstChild("BF") or nil
			end
			local deckPivot = stage:GetPivot().Position
			local spotY = if deckSpot ~= nil then deckSpot.Position.Y + deckSpot.Size.Y / 2 else deckPivot.Y
			deck = Instance.new("Part")
			deck.Name = "PFNCustomSongsDeck"
			deck.Anchored = true
			deck.CanCollide = true
			deck.CanQuery = false
			deck.CanTouch = false
			deck.CastShadow = false
			deck.TopSurface = Enum.SurfaceType.Smooth
			deck.BottomSurface = Enum.SurfaceType.Smooth
			deck.Transparency = 1
			deck.Size = Vector3.new(36, 1, 26)
			deck.CFrame = CFrame.new(deckPivot.X, spotY - 3.2, deckPivot.Z)
			deck.Parent = workspace
		end
		parkLobby(ctx)
		ctx.stageClock0 = os.clock()
		local okCues, cueErr = pcall(createStageCues, ctx)
		if okCues then
			ctx.stageSyncFn = function(now: number)
				syncStageCues(ctx, now)
			end
		else
			ctx.stageCueError = tostring(cueErr)
		end
	end, function(e)
		return debug.traceback(tostring(e), 2)
	end)
	if not ok then
		ctx.remoteStage = "present-failed"
		if clone ~= nil then
			pcall(function()
				clone:Destroy()
			end)
		end
		ctx.stageModel = nil
		restoreStageBackground(ctx)
		local tb = tostring(err)
		rep.stageScene = { present = false, map = info.mapName, error = tb, trace = string.sub(tb, 1, 900) }
		ctx.presentError = tb
		return false
	end
	local parts = 0
	pcall(function()
		parts = #clone:GetDescendants()
	end)
	rep.stageScene = {
		present = true,
		map = info.mapName,
		parts = parts,
		bgChanges = #(ctx.stageBgChanges or {}),
		cuesTotal = #info.cues,
		cuesFailed = ctx.stageCueError ~= nil and "all" or nil,
		prerollMs = info.prerollMax,
		changesTotal = #(info.changes or {}),
		switches = 0,
	}
	return true
end

local function restoreCustomStage(ctx: any)
	hideStageCues(ctx)
	ctx.stageSyncFn = nil
	if ctx.cueContainer ~= nil then
		pcall(function()
			ctx.cueContainer:Destroy()
		end)
		ctx.cueContainer = nil
	end
	ctx.stageCueObjects = nil
	ctx.stageMapName = nil
	restoreStageBackground(ctx)
	restoreLobbyPark(ctx)
	if ctx.stageModel ~= nil then
		pcall(function()
			ctx.stageModel:Destroy()
		end)
		ctx.stageModel = nil
	end
	if ctx.stageFolderCreated and ctx.stageFolder ~= nil and #ctx.stageFolder:GetChildren() == 0 then
		pcall(function()
			ctx.stageFolder:Destroy()
		end)
	end
	ctx.stageFolder = nil
	ctx.stageFolderCreated = false
end

local function showCreditOverlay(ctx: any, flipped: boolean): boolean
	local ok, res = pcall(function()
		local gui = getEventOverlay(ctx)
		if gui == nil then
			return false
		end
		local tweenService = game:GetService("TweenService")
		local x = flipped and 810 or 20
		local frame = Instance.new("Frame")
		frame.Name = "SongCredit"
		frame.BackgroundColor3 = Color3.fromRGB(242, 231, 196)
		frame.BorderSizePixel = 0
		frame.Position = UDim2.fromOffset(x, 750)
		frame.Size = UDim2.fromOffset(500, 260)
		frame.ZIndex = 60
		local label = Instance.new("TextLabel")
		label.BackgroundTransparency = 1
		label.Position = UDim2.fromOffset(20, 16)
		label.Size = UDim2.fromOffset(460, 228)
		label.Font = Enum.Font.GothamBold
		label.TextSize = 24
		label.TextColor3 = Color3.fromRGB(20, 20, 20)
		label.TextXAlignment = Enum.TextXAlignment.Left
		label.TextYAlignment = Enum.TextYAlignment.Top
		label.TextWrapped = true
		local lines: { string } = { tostring(ctx.rep.songName or "") }
		if type(ctx.songArtist) == "string" and ctx.songArtist ~= "" and ctx.songArtist ~= "Unknown artist" then
			table.insert(lines, "by " .. ctx.songArtist)
		end
		label.Text = table.concat(lines, "\n")
		label.ZIndex = 61
		label.Parent = frame
		frame.Parent = gui
		tweenService
			:Create(frame, TweenInfo.new(1, Enum.EasingStyle.Quint, Enum.EasingDirection.Out), {
				Position = UDim2.fromOffset(x, 415),
			})
			:Play()
		task.delay(7, function()
			if frame.Parent == nil then
				return
			end
			tweenService
				:Create(frame, TweenInfo.new(1, Enum.EasingStyle.Quint, Enum.EasingDirection.Out), {
					Position = UDim2.fromOffset(x, 750),
				})
				:Play()
			task.delay(1.1, function()
				frame:Destroy()
			end)
		end)
		return true
	end)
	return ok and res == true
end

local function showCenterText(ctx: any, text: string, color: Color3): boolean
	local ok, res = pcall(function()
		local gui = getEventOverlay(ctx)
		if gui == nil then
			return false
		end
		if ctx.centerText ~= nil then
			ctx.centerText:Destroy()
			ctx.centerText = nil
		end
		local label = Instance.new("TextLabel")
		label.Name = "CenterText"
		label.BackgroundTransparency = 1
		label.AnchorPoint = Vector2.new(0.5, 0.5)
		label.Position = UDim2.fromScale(0.5, 0.62)
		label.Size = UDim2.fromOffset(1100, 60)
		label.Font = Enum.Font.GothamBold
		label.TextSize = 30
		label.TextColor3 = color
		label.TextStrokeTransparency = 0.4
		label.Text = text
		label.TextTransparency = 1
		label.ZIndex = 60
		label.Parent = gui
		ctx.centerText = label
		local tweenService = game:GetService("TweenService")
		tweenService:Create(label, TweenInfo.new(0.4), { TextTransparency = 0 }):Play()
		task.delay(2.9, function()
			if label.Parent == nil then
				return
			end
			tweenService:Create(label, TweenInfo.new(2), { TextTransparency = 1 }):Play()
			task.delay(2.1, function()
				label:Destroy()
				if ctx.centerText == label then
					ctx.centerText = nil
				end
			end)
		end)
		return true
	end)
	return ok and res == true
end

local function flashOverlay(ctx: any, color: Color3, durationSec: number): boolean
	local ok, res = pcall(function()
		local gui = getEventOverlay(ctx)
		if gui == nil then
			return false
		end
		local frame = Instance.new("Frame")
		frame.Name = "Flash"
		frame.BackgroundColor3 = color
		frame.BackgroundTransparency = 0
		frame.BorderSizePixel = 0
		frame.Size = UDim2.fromScale(1, 1)
		frame.ZIndex = 100
		frame.Parent = gui
		local tweenService = game:GetService("TweenService")
		tweenService:Create(frame, TweenInfo.new(math.max(durationSec, 0.05)), { BackgroundTransparency = 1 }):Play()
		game:GetService("Debris"):AddItem(frame, durationSec + 0.5)
		return true
	end)
	return ok and res == true
end

local function chatReposition(ctx: any)
	if type(ctx.chatLines) ~= "table" then
		return
	end
	local n = #ctx.chatLines
	for i, line in ipairs(ctx.chatLines) do
		if line.Parent ~= nil then
			line.Position = UDim2.fromOffset(0, -((n - i + 1) * 38))
		end
	end
end

local function chatAdd(ctx: any, speaker: string, message: string): boolean
	local ok, res = pcall(function()
		local gui = getEventOverlay(ctx)
		if gui == nil then
			return false
		end
		if ctx.chatContainer == nil or ctx.chatContainer.Parent == nil then
			local container = Instance.new("Frame")
			container.Name = "Chat"
			container.BackgroundTransparency = 1
			container.AnchorPoint = Vector2.new(0, 1)
			container.Position = UDim2.fromOffset(10, -10)
			container.Size = UDim2.fromOffset(560, 240)
			container.ZIndex = 60
			container.Parent = gui
			ctx.chatContainer = container
			ctx.chatLines = {}
		end
		local line = Instance.new("Frame")
		line.BackgroundColor3 = Color3.fromRGB(0, 0, 0)
		line.BackgroundTransparency = 0.4
		line.BorderSizePixel = 0
		line.AnchorPoint = Vector2.new(0, 1)
		line.Position = UDim2.fromOffset(0, -38)
		line.Size = UDim2.fromOffset(540, 34)
		line.ZIndex = 60
		local label = Instance.new("TextLabel")
		label.BackgroundTransparency = 1
		label.Size = UDim2.fromScale(1, 1)
		label.Font = Enum.Font.Gotham
		label.TextSize = 20
		label.TextColor3 = Color3.fromRGB(255, 255, 255)
		label.TextXAlignment = Enum.TextXAlignment.Left
		label.Text = "<" .. speaker .. "> " .. message
		label.Parent = line
		line.Parent = ctx.chatContainer
		table.insert(ctx.chatLines, line)
		chatReposition(ctx)
		task.delay(6, function()
			if type(ctx.chatLines) == "table" then
				for i, existing in ipairs(ctx.chatLines) do
					if existing == line then
						table.remove(ctx.chatLines, i)
						break
					end
				end
			end
			if line.Parent ~= nil then
				line:Destroy()
			end
			chatReposition(ctx)
		end)
		return true
	end)
	return ok and res == true
end

local function chatClear(ctx: any)
	if type(ctx.chatLines) == "table" then
		for _, line in ipairs(ctx.chatLines) do
			if line.Parent ~= nil then
				line:Destroy()
			end
		end
	end
	ctx.chatLines = {}
end

local function dispatchTimelineItem(ctx: any, item: any)
	local counts = ctx.counts
	if item.kind == "oppHit" then
		if ctx.opponentSans then
			counts.oppHitSkippedSans += 1
			return
		end
		local globalsRef = ctx.refs.globals
		local statsFn = rawget(globalsRef, "getHealthStats")
		local okStats, stats = false, nil
		if type(statsFn) == "function" then
			okStats, stats = pcall(statsFn)
		end
		local health = type(stats) == "table" and rawget(stats, "currentHealth") or nil
		if type(health) ~= "number" or health <= HEALTH_FLOOR then
			counts.oppHitSkippedFloor += 1
			return
		end
		local setHealthFn = rawget(globalsRef, "setHealth")
		if type(setHealthFn) == "function" then
			local ok = pcall(setHealthFn, health - HEALTH_DRAIN)
			if ok then
				counts.oppHitApplied += 1
			else
				counts.oppHitFailed += 1
			end
		else
			local removeFn = rawget(globalsRef, "removeHealth")
			if type(removeFn) == "function" then
				local ok = pcall(removeFn, HEALTH_DRAIN)
				if ok then
					counts.oppHitApplied += 1
				else
					counts.oppHitFailed += 1
				end
			else
				counts.oppHitFailed += 1
			end
		end
		return
	end

	local name = item.name
	local params = item.params
	if name == "BPM Change" then
		-- Native: the converter already emitted top-level bpmChanges, which
		-- the engine maps in parseChart. Do not dispatch a second time.
		counts.bpmNativeSkipped += 1
		return
	end
	if name == "Camera Movement" then
		local target = type(params) == "table" and tonumber(params[1]) or nil
		local camFn = rawget(ctx.refs.globals, "doCamEvent")
		if type(camFn) ~= "function" or target == nil then
			counts.unsupportedEvents += 1
			return
		end
		local ok = pcall(camFn, { Target = target, Position = Vector2.zero })
		local setTargetFn = rawget(ctx.refs.globals, "setTarget")
		if type(setTargetFn) == "function" then
			pcall(setTargetFn, target)
		end
		if ok then
			counts.eventsFired += 1
		else
			counts.eventsFailed += 1
		end
		return
	end
	if name == "Camera Modulo Change" then
		if triggerImportedEvent(ctx, "Codename Camera Bop", params) then
			counts.eventsFired += 1
		else
			counts.eventsFailed += 1
		end
		return
	end
	if name == "Play Animation" then
		local p1 = type(params) == "table" and params[1] or nil
		local p2 = type(params) == "table" and params[2] or nil
		if type(p1) == "string" and tonumber(p1) == nil and type(p2) == "string" then
			-- Psych format [anim, character]: Afternight's native handler.
			if triggerImportedEvent(ctx, "Play Animation", params) then
				counts.eventsFired += 1
			else
				counts.eventsFailed += 1
			end
		elseif triggerImportedEvent(ctx, "Codename Play Animation", params) then
			counts.eventsFired += 1
		else
			counts.eventsFailed += 1
		end
		return
	end
	if name == "Scroll Speed Change" then
		-- Afternight's Codename handler is gated by Settings.SVChanges. The
		-- imported chart carries only a neutral SV anchor, so enabling the
		-- setting for its temporary gameplay clone is safe.
		if triggerImportedEvent(ctx, "Codename Scroll Speed Change", params) then
			counts.eventsFired += 1
		else
			counts.eventsFailed += 1
		end
		return
	end
	if name == "HScript Call" then
		-- Whitelist only; input is never evaluated. These two calls have no
		-- Afternight stage port without imported stage assets, so they are
		-- counted no-ops (documented partial support for firebrand).
		local callName = type(params) == "table" and params[1] or nil
		local callArg = type(params) == "table" and params[2] or nil
		local whitelisted = (
			callName == "beatSwitch"
			and type(callArg) == "string"
			and table.find({ "0", "1", "2", "3", "4" }, callArg) ~= nil
		) or (callName == "tankShoot" and callArg == "")
		if whitelisted then
			counts.whitelistedNoop += 1
			if #counts.whitelistedSamples < 10 then
				table.insert(counts.whitelistedSamples, tostring(callName) .. "(" .. tostring(callArg) .. ")")
			end
		else
			counts.unsupportedEvents += 1
			counts.unsupportedNames[tostring(callName)] = true
		end
		return
	end
	-- Psych Engine events routed to Afternight's native handlers (same
	-- parameter conventions), plus local ports of Frenemy custom events.
	if name == "Add Camera Zoom" or name == "Set Cam Zoom" or name == "Set Camera Zoom" then
		local mapped = name == "Add Camera Zoom" and "Add Camera Zoom" or "Set Camera Zoom"
		if triggerImportedEvent(ctx, mapped, params) then
			counts.eventsFired += 1
		else
			counts.eventsFailed += 1
		end
		return
	end
	if name == "Change Scroll Speed" or name == "Screen Shake" or name == "Hey!" then
		if triggerImportedEvent(ctx, name, params) then
			counts.eventsFired += 1
		else
			counts.eventsFailed += 1
		end
		return
	end
	if name == "Philly Glow" then
		local p1 = type(params) == "table" and params[1] or "1"
		if triggerImportedEvent(ctx, "Blammed Lights", { p1 }) then
			counts.eventsFired += 1
		else
			counts.eventsFailed += 1
		end
		return
	end
	if name == "Frenemy Song Credit" then
		local flipped = tostring(type(params) == "table" and params[1] or ""):lower() == "true"
		if showCreditOverlay(ctx, flipped) then
			counts.eventsFired += 1
		else
			counts.eventsFailed += 1
		end
		return
	end
	if name == "minecraftChat" then
		local speaker = tostring(type(params) == "table" and params[1] or "")
		local message = tostring(type(params) == "table" and params[2] or "")
		if speaker == "" then
			speaker = "Player"
		end
		if message == "" then
			message = "..."
		end
		if chatAdd(ctx, speaker, message) then
			counts.eventsFired += 1
		else
			counts.eventsFailed += 1
		end
		return
	end
	if name == "clearChat" then
		chatClear(ctx)
		counts.eventsFired += 1
		return
	end
	if name == "Image Flash" then
		-- Pack image itself is not staged by the converter; white flash port.
		local dur = math.clamp((tonumber(type(params) == "table" and params[2] or nil) or 900) / 1000, 0.1, 3)
		if flashOverlay(ctx, Color3.fromRGB(255, 255, 255), dur) then
			counts.eventsFired += 1
		else
			counts.eventsFailed += 1
		end
		return
	end
	if name == "Bluescreen" then
		local dur = math.clamp(tonumber(type(params) == "table" and params[1] or nil) or 2, 0.5, 5)
		if flashOverlay(ctx, Color3.fromRGB(0, 0, 255), dur) then
			counts.eventsFired += 1
		else
			counts.eventsFailed += 1
		end
		return
	end
	if name == "creditsMC" then
		local v1 = tostring(type(params) == "table" and params[1] or "")
		local v2 = tostring(type(params) == "table" and params[2] or "")
		if v1 == "" then
			v1 = tostring(ctx.rep.songName or "")
		end
		if v2 == "" then
			v2 = "Unknown"
		end
		if showCenterText(ctx, "Now playing: " .. v1 .. " - " .. v2, Color3.fromRGB(255, 255, 0)) then
			counts.eventsFired += 1
		else
			counts.eventsFailed += 1
		end
		return
	end
	if name == "Duet Cam" then
		ctx.duetCam = not ctx.duetCam
		local camFn = rawget(ctx.refs.globals, "doCamEvent")
		if type(camFn) == "function" then
			local okCam = pcall(camFn, { Target = ctx.duetCam and 2 or 1, Position = Vector2.zero })
			if okCam then
				counts.eventsFired += 1
			else
				counts.eventsFailed += 1
			end
		else
			counts.eventsFailed += 1
		end
		return
	end
	if name == "Change Character" then
		local targetName = tostring(type(params) == "table" and params[1] or ""):lower()
		local newChar = tostring(type(params) == "table" and params[2] or "")
		if targetName == "gf" or targetName == "girlfriend" then
			-- No local GF rig to swap; counted as handled.
			counts.eventsFired += 1
			return
		end
		local side = (targetName == "dad" or targetName == "opponent") and "L" or "R"
		local iconKey = newChar
		if type(ctx.characterIcons) == "table" and ctx.characterIcons[newChar:lower()] ~= nil then
			iconKey = tostring(ctx.characterIcons[newChar:lower()])
		end
		local iconRel: any = nil
		if type(ctx.manifestIcons) == "table" then
			iconRel = ctx.manifestIcons[iconKey] or ctx.manifestIcons[iconKey:lower()]
			if iconRel == nil then
				for key, value in pairs(ctx.manifestIcons) do
					if tostring(key):lower() == iconKey:lower() then
						iconRel = value
						break
					end
				end
			end
		end
		local content = iconRel ~= nil and loadLocalContent(ctx.basePath, iconRel) or nil
		local loadIconFn = rawget(ctx.refs.globals, "loadIcon")
		if content ~= nil and type(loadIconFn) == "function" then
			local meta: any = {
				Asset = content,
				Size = Vector2.new(150, 150),
				IconCount = 1,
				Facing = side,
				FlipAutomatically = true,
			}
			local okIcon, iconRes = atGameIdentity(function()
				return loadIconFn(
					side == "L" and "Player1" or "Player2",
					meta,
					nil,
					side == "L" and "Left" or "Right",
					3
				)
			end)
			if okIcon and iconRes ~= nil then
				counts.eventsFired += 1
			else
				counts.eventsFailed += 1
			end
		else
			counts.unsupportedEvents += 1
			counts.unsupportedNames["Change Character"] = true
		end
		return
	end
	counts.unsupportedEvents += 1
	counts.unsupportedNames[tostring(name)] = true
end

local function schedulerLoop(ctx: any)
	local idx = 1
	local timeline = ctx.timeline
	while ctx.alive and activeCtx == ctx and (ctx.phase == "playing" or ctx.phase == "finishing") do
		local now = nowMs(ctx)
		if now >= 0 then
			while idx <= #timeline and timeline[idx].time <= now do
				dispatchTimelineItem(ctx, timeline[idx])
				idx += 1
			end
		end
		if ctx.stageSyncFn then
			local okSync, errSync = pcall(ctx.stageSyncFn, now)
			if not okSync then
				ctx.stageSyncFn = nil
				if type(ctx.rep.stageScene) == "table" then
					ctx.rep.stageScene.syncError = tostring(errSync)
				end
			end
		end
		task.wait(0.05)
	end
end

-- ---------------------------------------------------------------------------
-- Teardown / stop
-- ---------------------------------------------------------------------------

local function restoreTempSettings(ctx: any): boolean
	if not ctx.settingsApplied or ctx.settingsRestored then
		return true
	end
	local dataTable = ctx.dataTable
	local saved = ctx.savedSettings
	if type(dataTable) ~= "table" or type(saved) ~= "table" then
		return false
	end
	rawset(dataTable, "FakeOpponentInput", saved.FakeOpponentInput)
	rawset(dataTable, "DisableOpponentStrums", saved.DisableOpponentStrums)
	rawset(dataTable, "MedalAutoclip", saved.MedalAutoclip)
	rawset(dataTable, "AutomaticBotplay", saved.AutomaticBotplay)
	rawset(dataTable, "SVChanges", saved.SVChanges)
	rawset(dataTable, "OpponentIcon", saved.OpponentIcon)
	rawset(dataTable, "OpponentIconPack", saved.OpponentIconPack)
	ctx.settingsRestored = true
	return rawget(dataTable, "FakeOpponentInput") == saved.FakeOpponentInput
		and rawget(dataTable, "DisableOpponentStrums") == saved.DisableOpponentStrums
		and rawget(dataTable, "MedalAutoclip") == saved.MedalAutoclip
		and rawget(dataTable, "AutomaticBotplay") == saved.AutomaticBotplay
		and rawget(dataTable, "SVChanges") == saved.SVChanges
		and rawget(dataTable, "OpponentIcon") == saved.OpponentIcon
		and rawget(dataTable, "OpponentIconPack") == saved.OpponentIconPack
end

local function doTeardown(ctx: any): any
	local report: any = ctx.teardownReport
	local function step(stepName: string, fn: any): boolean
		if ctx.cleanupDone[stepName] then
			report[stepName] = "ok (already completed)"
			return true
		end
		local ok, err = pcall(fn)
		if ok then
			ctx.cleanupDone[stepName] = true
			report[stepName] = "ok"
		else
			report[stepName] = "FAIL: " .. tostring(err)
		end
		return ok
	end

	step("scheduler-off", function()
		ctx.alive = false
	end)
	step("solo-board", function()
		restoreSoloBoard(ctx)
	end)
	step("custom-stage", function()
		restoreCustomStage(ctx)
	end)
	step("abruptGameEnd", function()
		if ctx.loadAttempted and not ctx.endedNaturally then
			local fn = rawget(ctx.refs.env, "abruptGameEnd")
			if type(fn) ~= "function" then
				error("abruptGameEnd unavailable during cleanup")
			end
			local ok, err = atGameIdentity(function()
				return fn()
			end)
			if not ok then
				error(err)
			end
		end
	end)
	step("leaveLoadingState", function()
		if ctx.loadingTouched then
			local fn = rawget(ctx.refs.env, "leaveLoadingState")
			if type(fn) ~= "function" then
				error("leaveLoadingState unavailable during cleanup")
			end
			local ok, err = atGameIdentity(function()
				return fn()
			end)
			if not ok then
				error(err)
			end
		end
	end)
	step("wait-clearup-unload", function()
		if ctx.loadAttempted then
			local state = ctx.refs.state
			local deadline = os.clock() + 5
			while
				(rawget(state, "inSong") ~= false or rawget(state, "loadedSong") ~= false) and os.clock() < deadline
			do
				task.wait(0.1)
			end
			if rawget(state, "inSong") ~= false or rawget(state, "loadedSong") ~= false then
				error("idle flags still true after clearUp")
			end
			-- clearUp schedules the audio unload ~1s later; wait it out
			-- before the run is considered replayable.
			task.wait(1.15)
		end
	end)
	step("hud-settings", function()
		if ctx.hudSettingsPatched then
			local hudApi = ctx.hudApi
			if type(hudApi) ~= "table" then
				error("HUD API unavailable while restoring settings")
			end
			rawset(hudApi, "Settings", ctx.prevHudSettings)
			if rawget(hudApi, "Settings") ~= ctx.prevHudSettings then
				error("HUD API settings were not restored")
			end
			ctx.hudSettingsPatched = false
		end
	end)
	step("settings", function()
		if not restoreTempSettings(ctx) then
			error("temporary settings were not restored")
		end
	end)
	step("stageRemote", function()
		local nf = ctx.refs.networkFunctions
		if type(nf) ~= "table" then
			error("NetworkFunctions unavailable during cleanup")
		end
		rawset(nf, "stageRemote", ctx.prevStageRemote)
		if rawget(nf, "stageRemote") ~= ctx.prevStageRemote then
			error("stageRemote was not restored")
		end
	end)
	step("require", function()
		if ctx.reqPatched then
			local env = ctx.requireEnv or ctx.refs.env
			if rawget(env, "require") == ctx.requireWrapper then
				rawset(env, "require", ctx.prevRequire)
			end
			ctx.reqPatched = false
		end
	end)
	step("registry-audio", function()
		local installed = ctx.modRecord
		if type(installed) ~= "table" and type(M._installedMods) == "table" then
			installed = M._installedMods[ctx.modName]
		end
		if type(installed) == "table" and type(installed.entry) == "table" then
			local songs = rawget(installed.entry, "Songs")
			local entry = type(songs) == "table" and rawget(songs, ctx.registryKey) or nil
			if type(entry) == "table" then
				rawset(entry, "Audio", ctx.prevAudio)
			end
		end
	end)
	step("custom-overlay", function()
		if ctx.overlayGui ~= nil then
			ctx.overlayGui:Destroy()
			ctx.overlayGui = nil
		end
	end)
	step("countdown-assets", function()
		if ctx.countdownFolder ~= nil then
			ctx.countdownFolder:Destroy()
			ctx.countdownFolder = nil
		end
		if ctx.countdownRoot ~= nil and ctx.countdownRootCreated then
			if #ctx.countdownRoot:GetChildren() == 0 then
				ctx.countdownRoot:Destroy()
			end
			ctx.countdownRoot = nil
		end
		if ctx.countdownContainer ~= nil and ctx.countdownContainerCreated then
			if #ctx.countdownContainer:GetChildren() == 0 then
				ctx.countdownContainer:Destroy()
			end
			ctx.countdownContainer = nil
		end
	end)
	step("holder", function()
		local holder = ctx.holder
		if holder ~= nil then
			holder:Destroy()
		end
		local chartMod = ctx.chartMod
		if chartMod ~= nil then
			pcall(function()
				chartMod:Destroy()
			end)
		end
	end)
	-- Guard comes off last: it stays active for the whole teardown above.
	step("namecall-guard", function()
		if guard.installed and not restoreGuard() then
			error("namecall guard restore failed")
		end
	end)

	local allOk = true
	for _, status in pairs(report) do
		if type(status) == "string" and string.sub(status, 1, 5) == "FAIL:" then
			allOk = false
		end
	end
	report.ok = allOk
	report.blockedNamecalls = guard.samples
	report.blockedNamecallCount = guard.blocked
	return report
end

function M.stop()
	local rep: any = { stage = "stop", ok = false }
	if activeCtx == nil then
		rep.stage = "idle"
		rep.ok = true
		M.lastReport = rep
		return rep
	end
	local ctx = activeCtx
	if ctx.phase == "preparing" or ctx.phase == "finishing" then
		rep.stage = "busy"
		rep.err = "Wait for startup/finish to return, then retry stop()"
		M.lastReport = rep
		return rep
	end
	ctx.phase = "cleaning"
	local cleanup = doTeardown(ctx)
	rep.cleanup = cleanup
	rep.ok = cleanup.ok == true
	rep.counts = ctx.counts
	rep.soloBoard = ctx.rep.soloBoard
	rep.avatars = ctx.rep.avatars
	rep.stageScene = ctx.rep.stageScene
	if rep.ok then
		-- Safety net: if clearUp left the local character falling far below
		-- the stage (its lobby floor was parked during the song), put them
		-- back at a lobby spawn with zero velocity.
		pcall(function()
			local plr = game:GetService("Players").LocalPlayer
			local char = plr and plr.Character
			local hrp = char and char:FindFirstChild("HumanoidRootPart")
			local pivotY = -math.huge
			pcall(function()
				pivotY = ctx.soloStage:GetPivot().Position.Y
			end)
			if hrp ~= nil and hrp.Position.Y < pivotY - 60 then
				local spawn: any = nil
				for _, d in ipairs(workspace:GetDescendants()) do
					if d:IsA("SpawnLocation") then
						spawn = d
						break
					end
				end
				if spawn ~= nil then
					hrp.AssemblyLinearVelocity = Vector3.zero
					hrp.CFrame = CFrame.new(spawn.Position + Vector3.new(0, 4, 0))
					local hum = char:FindFirstChildOfClass("Humanoid")
					if hum ~= nil then
						hum:ChangeState(Enum.HumanoidStateType.GettingUp)
					end
				end
			end
		end)
		activeCtx = nil
		M.playing = false
		rep.stage = "stopped"
		if not suppressSelectorReopen and type(reopenSoloSelector) == "function" then
			local okReopen, errReopen = reopenSoloSelector(ctx)
			rep.reopenedSelector = okReopen
			if not okReopen then
				rep.reopenErr = errReopen
			end
		end
	else
		rep.stage = "cleanup-incomplete"
		rep.err = "one or more cleanup steps failed; stop() may be retried"
	end
	M.lastReport = rep
	return rep
end

local function watcherLoop(ctx: any)
	while ctx.alive and activeCtx == ctx and ctx.phase == "playing" do
		task.wait(0.5)
		if not ctx.alive or activeCtx ~= ctx or ctx.phase ~= "playing" then
			break
		end
		if ctx.refreshSolo then
			local ok, err = pcall(ctx.refreshSolo)
			if not ok then
				ctx.rep.presentationError = tostring(err)
				ctx.refreshSolo = nil
			end
		end
		local sp = rawget(ctx.refs.globals, "songPlayer")
		if type(sp) ~= "table" then
			continue
		end
		local tl = rawget(sp, "timeLength")
		local tp = rawget(sp, "timePosition")
		local paused = rawget(sp, "paused")
		local state = ctx.refs.state
		if rawget(state, "inSong") == false and rawget(state, "loadedSong") == false then
			ctx.rep.finish_ok = false
			ctx.rep.finish_err = "Afternight cleared the song before the natural end"
			ctx.rep.stage = "engine-ended"
			ctx.endedNaturally = false
			ctx.phase = "ended"
			ctx.alive = false
			hideStageCues(ctx)
			M.lastReport = ctx.rep
			task.defer(function()
				if activeCtx == ctx then
					M.stop()
				end
			end)
			break
		end
		if type(tl) == "number" and tl > 0 and type(tp) == "number" and paused == false and (tl - tp) <= 0.25 then
			ctx.phase = "finishing"
			local endFn = rawget(ctx.refs.globals, "endSong") or rawget(ctx.refs.env, "endSong")
			-- Restore the parked lobby and native booth BEFORE clearUp runs
			-- inside endSong, or the respawn logic loses its floor/spawn.
			restoreCustomStage(ctx)
			local ok = false
			local err: any = "endSong unavailable"
			if type(endFn) == "function" then
				ok, err = atGameIdentity(function()
					return endFn(true)
				end)
			end
			ctx.rep.finish_ok = ok
			if not ok then
				ctx.rep.finish_err = tostring(err)
			end
			ctx.endedNaturally = ok
			ctx.phase = "ended"
			ctx.alive = false
			hideStageCues(ctx)
			-- Keep both network guards active while the results screen is open.
			-- The user calls stop() after dismissing or reviewing local results;
			-- teardown then waits out clearUp's delayed audio unload.
			ctx.rep.stage = ok and "ended-results" or "end-failed-stop-required"
			M.lastReport = ctx.rep
			if ok then
				-- Brief results grace, then auto-clean and reopen the solo
				-- selector so another song can be picked without a restart.
				task.delay(3, function()
					if activeCtx == ctx then
						M.stop()
					end
				end)
			end
			break
		end
	end
end

-- ---------------------------------------------------------------------------
-- Audio: local files only, via getcustomasset + Content.fromUri
-- ---------------------------------------------------------------------------

local function buildAudioInfo(basePath: string, song: any, diffEntry: any): (any, string?)
	local audioList = rawget(diffEntry, "audio")
	if type(audioList) ~= "table" or #audioList == 0 then
		audioList = rawget(song, "audio")
	end
	if type(audioList) ~= "table" or #audioList == 0 then
		return nil, "no audio entries in manifest for this song/difficulty"
	end
	local inst: any = nil
	local voices: any = nil
	local voicesBF: any = nil
	local voicesOpp: any = nil
	for _, a in ipairs(audioList) do
		if type(a) == "table" then
			local name = tostring(rawget(a, "name") or "")
			local role = tostring(rawget(a, "role") or "")
			if role == "instrumental" or name == "Inst" then
				inst = a
			elseif role == "player-vocals" or name == "Voices-bf" or name == "VoicesBF" then
				voicesBF = a
			elseif role == "opponent-vocals" or (string.sub(name, 1, 7) == "Voices-" and name ~= "Voices") then
				voicesOpp = a
			elseif role == "vocals" or name == "Voices" then
				voices = a
			end
		end
	end
	if inst == nil then
		return nil, "no instrumental audio entry"
	end
	local function toContent(entry: any): (any, string?)
		local rel = rawget(entry, "path")
		if not isSafeRel(rel) then
			return nil, "unsafe audio path: " .. tostring(rel)
		end
		if type(getcustomassetFn) ~= "function" then
			return nil, "getcustomasset unavailable"
		end
		local okUri, uri = pcall(getcustomassetFn, joinPath(basePath, rel))
		if not okUri or type(uri) ~= "string" or uri == "" then
			return nil, "getcustomasset failed for " .. tostring(rel) .. ": " .. tostring(uri)
		end
		local okContent, content = pcall(function()
			return Content.fromUri(uri)
		end)
		if not okContent then
			return nil, "Content.fromUri failed for " .. tostring(rel) .. ": " .. tostring(content)
		end
		local isContent = false
		pcall(function()
			isContent = typeof(content) == "Content"
		end)
		if not isContent then
			return nil, "not a Content value for " .. tostring(rel)
		end
		return content, nil
	end

	local instContent, err = toContent(inst)
	if instContent == nil then
		return nil, err
	end
	if voicesBF ~= nil and voicesOpp ~= nil then
		local bfContent, errBF = toContent(voicesBF)
		if bfContent == nil then
			return nil, errBF
		end
		local oppContent, errOpp = toContent(voicesOpp)
		if oppContent == nil then
			return nil, errOpp
		end
		return {
			Instrumental = instContent,
			VoicesBF = bfContent,
			VoicesOpp = oppContent,
			SoundNames = { "Instrumental", "VoicesBF", "VoicesOpp" },
			MainSound = "Instrumental",
			Volume = 1,
		},
			nil
	end
	if voices ~= nil then
		local voicesContent, errV = toContent(voices)
		if voicesContent == nil then
			return nil, errV
		end
		return { Instrumental = instContent, Voices = voicesContent, Volume = 1 }, nil
	end
	if voicesBF ~= nil or voicesOpp ~= nil then
		local only = voicesBF or voicesOpp
		local onlyContent, errOnly = toContent(only)
		if onlyContent == nil then
			return nil, errOnly
		end
		return { Instrumental = instContent, Voices = onlyContent, Volume = 1 }, nil
	end
	return { Instrumental = instContent, Volume = 1 }, nil
end

local function instancePosition(inst: any): Vector3?
	local ok, res = pcall(function()
		if inst:IsA("BasePart") then
			return inst.Position
		end
		if inst:IsA("Model") then
			return inst:GetPivot().Position
		end
		local part = inst:FindFirstChildWhichIsA("BasePart", true)
		return part and part.Position or nil
	end)
	if ok and typeof(res) == "Vector3" then
		return res
	end
	return nil
end

-- Afternight's loadSong expects a real stage context: the stage argument
-- drives Singleplayer detection, stageRemote, cameras and bot creation.
-- The supported entry flow is therefore: the player walks to a solo
-- Speaker, chooses BF (R) or Dad (L) themselves, Afternight opens its
-- native solo selector, and only then do we capture that Speaker stage.
-- This deliberately rejects arbitrary-place plays from the lobby.
local function findSoloStageContext(refs: any): (any, string?, any)
	local selector = refs.selector
	local selectorSolo = type(selector) == "table" and rawget(selector, "isSingleplayer") == true
	local selectorSide = type(selector) == "table" and rawget(selector, "curSide") or nil
	local inSongSelect = rawget(refs.state, "inSongSelect") == true
	local info: any = {
		selectorSolo = selectorSolo,
		selectorSide = selectorSide,
		inSongSelect = inSongSelect,
		candidates = {},
	}
	local playersService = game:GetService("Players")
	local localPlayer = playersService.LocalPlayer
	if localPlayer == nil then
		return nil, "LocalPlayer unavailable", info
	end
	local character = localPlayer.Character
	local hrp = nil
	if character ~= nil then
		hrp = character:FindFirstChild("HumanoidRootPart") or character:FindFirstChildOfClass("BasePart")
	end
	if hrp == nil then
		return nil, "LocalPlayer character/HumanoidRootPart unavailable", info
	end
	local desiredSide: string? = nil
	if selectorSolo and (selectorSide == "L" or selectorSide == "R") then
		desiredSide = selectorSide
	end
	local stages = game:GetService("Workspace"):FindFirstChild("Stages")
	if stages == nil then
		return nil, "Workspace.Stages unavailable", info
	end
	local candidates: { any } = {}
	for stageIndex, stage in ipairs(stages:GetChildren()) do
		if stage.Name == "Speaker" then
			local spots = stage:FindFirstChild("Spots")
			if spots ~= nil then
				local singleAttr = stage:GetAttribute("Singleplayer") == true
				for _, spot in ipairs(spots:GetChildren()) do
					local spotSide: string? = nil
					if spot.Name == "BF" then
						spotSide = "R"
					elseif spot.Name == "Dad" then
						spotSide = "L"
					end
					if spotSide ~= nil and (desiredSide == nil or spotSide == desiredSide) then
						local p = instancePosition(spot)
						if p ~= nil then
							table.insert(candidates, {
								stage = stage,
								stageIndex = stageIndex,
								spot = spot.Name,
								spotInstance = spot,
								side = spotSide,
								dist = (p - hrp.Position).Magnitude,
								singleplayerAttr = singleAttr,
							})
						end
					end
				end
			end
		end
	end
	table.sort(candidates, function(a: any, b: any): boolean
		return a.dist < b.dist
	end)
	for i, c in ipairs(candidates) do
		if i > 5 then
			break
		end
		table.insert(
			info.candidates,
			string.format("#%d %s dist=%.1f single=%s", c.stageIndex, c.spot, c.dist, tostring(c.singleplayerAttr))
		)
	end
	local best = candidates[1]
	if best == nil then
		return nil, "no BF/Dad Speaker spot found for side " .. tostring(desiredSide or "any"), info
	end
	local serverSolo = selectorSolo and inSongSelect
	if best.dist > SOLO_SPOT_MAX_DIST then
		return nil,
			string.format(
				"player is not on a solo Speaker %s spot (nearest dist %.1f > %.1f); enter a solo Speaker spot first",
				best.spot,
				best.dist,
				SOLO_SPOT_MAX_DIST
			),
			info
	end
	if not serverSolo and best.singleplayerAttr ~= true then
		return nil,
			"no server-verified solo context (selector.isSingleplayer/inSongSelect or stage Singleplayer attribute); enter a solo Speaker spot and wait for Afternight's selector",
			info
	end
	best.selectorSolo = serverSolo
	best.desiredSide = desiredSide
	return best, nil, info
end

local function buildChartSource(chartJson: string): string
	-- A single literal for a whole chart can fail to load as a
	-- ModuleScript once it gets large (observed at ~84k chars). Emit the
	-- JSON as a concatenation of small long-bracket literals instead.
	-- Long brackets avoid escaping JSON quotes, keeping dense charts below
	-- both the Source limit and the review limit.
	local parts: { string } = {}
	local chunkSize = 12000
	local i = 1
	local n = #chartJson
	while i <= n do
		local first = string.byte(chartJson, i)
		if first == 10 or first == 13 then
			table.insert(parts, string.format("%q", string.sub(chartJson, i, i)))
			i += 1
			continue
		end
		local j = math.min(i + chunkSize - 1, n)
		while j < n do
			local b = string.byte(chartJson, j + 1)
			if b ~= nil and b >= 128 and b < 192 then
				j += 1
			else
				break
			end
		end
		if j < n then
			local nextByte = string.byte(chartJson, j + 1)
			if nextByte == 10 or nextByte == 13 then
				j += 1
			end
		end
		local piece = string.sub(chartJson, i, j)
		local level = 0
		while string.find(piece, "]" .. string.rep("=", level) .. "]", 1, true) ~= nil do
			level += 1
		end
		local eq = string.rep("=", level)
		table.insert(parts, "[" .. eq .. "[" .. piece .. "]" .. eq .. "]")
		i = j + 1
	end
	return "return " .. table.concat(parts, " .. ")
end

reopenSoloSelector = function(ctx: any): (boolean, string?)
	local refs = ctx.refs
	if type(refs) ~= "table" then
		return false, "no refs"
	end
	local selector = refs.selector
	local nf = refs.networkFunctions
	local listeners = type(nf) == "table" and rawget(nf, "remoteListen") or nil
	local handler = type(listeners) == "table" and rawget(listeners, "SetSongSelector") or nil
	if type(handler) ~= "function" or type(selector) ~= "table" then
		return false, "SetSongSelector unavailable"
	end
	local localPlayer = game:GetService("Players").LocalPlayer
	local character = localPlayer ~= nil and localPlayer.Character or nil
	local hrp = nil
	if character ~= nil then
		hrp = character:FindFirstChild("HumanoidRootPart") or character:FindFirstChildOfClass("BasePart")
	end
	if hrp == nil then
		return false, "no character"
	end
	local spotPos = ctx.soloSpotInstance ~= nil and instancePosition(ctx.soloSpotInstance) or nil
	if spotPos == nil or (spotPos - hrp.Position).Magnitude > SOLO_SPOT_MAX_DIST then
		return false, "player no longer on the solo spot"
	end
	local cameraForShow: any = workspace.CurrentCamera
	if ctx.soloStage ~= nil then
		local cams = ctx.soloStage:FindFirstChild("Cameras")
		local camPart = cams ~= nil and cams:FindFirstChild("Camera") or nil
		if camPart ~= nil and camPart:IsA("BasePart") then
			cameraForShow = camPart
		end
	end
	if cameraForShow == nil then
		return false, "no camera for selector"
	end
	local playersTable: any = { L = {}, R = {} }
	if ctx.soloSide == "L" or ctx.soloSide == "R" then
		playersTable[ctx.soloSide][1] = localPlayer
	end
	local ok, err =
		pcall(handler, true, true, { Cameras = { Camera = cameraForShow } }, ctx.soloSide, true, playersTable)
	return ok, ok and nil or tostring(err)
end

local function installCountdownAssets(ctx: any, basePath: string, manifest: any): (boolean, string?)
	local countdown = rawget(manifest, "countdown")
	if type(countdown) ~= "table" then
		return true, nil
	end
	if type(getcustomassetFn) ~= "function" then
		return false, "getcustomasset unavailable"
	end
	local localPlayer = game:GetService("Players").LocalPlayer
	if localPlayer == nil then
		return false, "LocalPlayer unavailable"
	end
	local atlasRel = rawget(countdown, "afternightXml") == nil and rawget(countdown, "atlas")
		or rawget(countdown, "atlas")
	local xmlRel = rawget(countdown, "afternightXml") or rawget(countdown, "xml")
	if not isSafeRel(atlasRel) or not isSafeRel(xmlRel) then
		return false, "unsafe countdown asset path"
	end
	local okAtlas, atlasUri = pcall(getcustomassetFn, joinPath(basePath, atlasRel))
	if not okAtlas or type(atlasUri) ~= "string" or atlasUri == "" then
		return false, "countdown atlas getcustomasset failed: " .. tostring(atlasUri)
	end
	local okXml, xmlText = readWorkspaceText(joinPath(basePath, xmlRel))
	if not okXml then
		return false, "countdown xml read failed: " .. tostring(xmlText)
	end
	local sounds = rawget(countdown, "sounds")
	if type(sounds) ~= "table" then
		return false, "countdown sounds missing in manifest"
	end
	local gui = localPlayer:FindFirstChild("PlayerGui")
	if gui == nil then
		return false, "PlayerGui unavailable"
	end
	local container = gui:FindFirstChild("__AssetContainer")
	ctx.countdownContainerCreated = false
	if container == nil then
		container = Instance.new("ScreenGui")
		container.Name = "__AssetContainer"
		container.ResetOnSpawn = false
		container.Parent = gui
		ctx.countdownContainerCreated = true
	end
	ctx.countdownContainer = container
	local root = container:FindFirstChild("Countdowns")
	ctx.countdownRootCreated = false
	if root == nil then
		root = Instance.new("Folder")
		root.Name = "Countdowns"
		root.Parent = container
		ctx.countdownRootCreated = true
	end
	ctx.countdownRoot = root
	local existing = root:FindFirstChild("PFNCountdown")
	if existing ~= nil then
		existing:Destroy()
	end
	local folder = Instance.new("Folder")
	folder.Name = "PFNCountdown"
	folder:SetAttribute("Scale", 0.45)
	ctx.countdownFolder = folder
	local steps = {
		{ "Three", "three", "3" },
		{ "Two", "two", "2" },
		{ "One", "one", "1" },
		{ "Go", "go", "Go" },
	}
	local stepsMap = rawget(countdown, "steps")
	for _, step in ipairs(steps) do
		local stepName = step[1]
		local soundKey = step[2]
		local soundName = step[3]
		local value = Instance.new("StringValue")
		value.Name = stepName
		value:SetAttribute("Factor", 1)
		value.Parent = folder
		local stepRel = type(stepsMap) == "table" and rawget(stepsMap, soundKey) or nil
		if isSafeRel(stepRel) then
			-- Static cropped GF frame: Afternight's non-sprite countdown path.
			-- (XML sprite modules created by the executor fail to require
			-- from the game thread in Frost, so steps are preferred.)
			local okUri, uri = pcall(getcustomassetFn, joinPath(basePath, stepRel))
			if not okUri or type(uri) ~= "string" or uri == "" then
				return false, "countdown step getcustomasset failed for " .. tostring(soundKey)
			end
			value.Value = uri
		else
			value.Value = atlasUri
			local xmlMod = Instance.new("ModuleScript")
			xmlMod.Name = "XML"
			local okSrc, errSrc = pcall(function()
				xmlMod.Source = "return " .. string.format("%q", xmlText)
			end)
			if not okSrc then
				return false, "countdown xml source failed: " .. tostring(errSrc)
			end
			xmlMod.Parent = value
		end
	end
	local audioFolder = Instance.new("Folder")
	audioFolder.Name = "Audio"
	audioFolder.Parent = folder
	for _, step in ipairs(steps) do
		local soundKey = step[2]
		local soundName = step[3]
		local rel = rawget(sounds, soundKey)
		if not isSafeRel(rel) then
			return false, "unsafe countdown sound path for " .. tostring(soundKey)
		end
		local okUri, uri = pcall(getcustomassetFn, joinPath(basePath, rel))
		if not okUri or type(uri) ~= "string" or uri == "" then
			return false, "countdown sound getcustomasset failed for " .. tostring(soundKey)
		end
		local sound = Instance.new("Sound")
		sound.Name = soundName
		sound.SoundId = uri
		sound.Volume = 1
		sound.Parent = audioFolder
	end
	folder.Parent = root
	return true, nil
end

local function hideSongSelectorForPlay(ctx: any): (boolean, string?)
	local state = ctx.refs.state
	local inSongSelect = rawget(state, "inSongSelect")
	if inSongSelect == false then
		return true, nil
	end
	if inSongSelect ~= true then
		return false, "song-selector state is unknown"
	end
	local listeners = rawget(ctx.refs.networkFunctions, "remoteListen")
	local hideHandler = type(listeners) == "table" and rawget(listeners, "SetSongSelector") or nil
	if type(hideHandler) ~= "function" then
		return false, "NetworkFunctions.remoteListen.SetSongSelector unavailable"
	end

	-- Hiding Afternight's native selector normally flushes local Favorites and
	-- Recents through DataManager. Do not let this imported play create those
	-- writes; the remote guard is also active around the handler.
	local dm = ctx.refs.dataManager
	local originalSetData = type(dm) == "table" and rawget(dm, "SetData") or nil
	local setDataWrapper: any = nil
	if type(originalSetData) == "function" then
		setDataWrapper = function(self: any, key: any, ...)
			if key == "Favorites" or key == "Recents" then
				ctx.counts.menuPersistenceWritesBlocked += 1
				return nil
			end
			return originalSetData(self, key, ...)
		end
		local okPatch = pcall(function()
			rawset(dm, "SetData", setDataWrapper)
		end)
		if not okPatch or rawget(dm, "SetData") ~= setDataWrapper then
			return false, "could not temporarily suppress selector Favorites/Recents writes"
		end
	end

	local selector = ctx.refs.selector
	local okHide, hideErr = atGameIdentity(function()
		return hideHandler(
			false,
			selector.isSingleplayer,
			nil,
			selector.curSide,
			selector.showCopyright,
			selector.players
		)
	end)
	local dataRestoreOk = true
	if setDataWrapper ~= nil and rawget(dm, "SetData") == setDataWrapper then
		dataRestoreOk = pcall(function()
			rawset(dm, "SetData", originalSetData)
		end) and rawget(dm, "SetData") == originalSetData
	end
	if not dataRestoreOk then
		return false, "DataManager.SetData could not be restored after hiding selector"
	end
	if not okHide then
		return false, tostring(hideErr)
	end
	if rawget(state, "inSongSelect") ~= false then
		return false, "SetSongSelector(false) did not clear inSongSelect"
	end
	ctx.selectorHidden = true
	return true, nil
end

-- ---------------------------------------------------------------------------
-- Play
-- ---------------------------------------------------------------------------

startLocalPlay = function(modNameArg: any, songQuery: any, diffQuery: any, rateArg: any)
	local rep: any = { stage = "init", ok = false, gates = {} }
	if activeCtx ~= nil then
		if activeCtx.phase == "ended" then
			local stopRep = M.stop()
			rep.previousEndedCleanup = stopRep
			if not stopRep.ok then
				rep.stage = "cleanup-incomplete"
				rep.err = "previous finished run could not be cleaned up; call stop()"
				M.lastReport = rep
				return rep
			end
		else
			rep.stage = "already-playing"
			rep.err = "a local song is already loading/playing; call stop() first"
			M.lastReport = rep
			return rep
		end
	end
	local modName = tostring(modNameArg or M._modName)
	local modRecord = type(M._installedMods) == "table" and M._installedMods[modName] or nil
	if modRecord == nil then
		rep.stage = "mod-not-installed"
		rep.err = "mod is not installed: " .. modName
		rep.modName = modName
		M.lastReport = rep
		return rep
	end
	local basePath = modRecord.basePath
	rep.modName = modName
	rep.basePath = basePath

	local okPf, pf = preflightImpl(basePath, modName, true)
	for k, v in pairs(pf.gates) do
		rep.gates[k] = v
	end
	rep.pools_before = pf.pools
	if not okPf then
		rep.stage = pf.stage
		rep.errors = pf.errors
		M.lastReport = rep
		return rep
	end

	local refs = M._refs
	local manifest, manifestErr = loadManifest(basePath)
	if manifest == nil then
		rep.stage = "manifest-failed"
		rep.err = manifestErr
		M.lastReport = rep
		return rep
	end
	local song, songKey = findSong(manifest, songQuery)
	if song == nil then
		rep.stage = "song-not-found"
		rep.err = "no manifest song matching: " .. tostring(songQuery)
		M.lastReport = rep
		return rep
	end
	local diffEntry = findDifficultyEntry(song, diffQuery)
	if diffEntry == nil then
		rep.stage = "difficulty-not-found"
		rep.err = "no difficulty matching: " .. tostring(diffQuery)
		M.lastReport = rep
		return rep
	end
	local diffKey = canonicalDiffName(refs, diffEntry)
	local rate = 1
	if type(rateArg) == "number" and rateArg >= 0.5 and rateArg <= 2 then
		rate = rateArg
	end
	rep.songId = songKey
	rep.modTitle = displayName(rawget(manifest, "title"), modName)
	rep.songName = displayName(rawget(song, "title"), songKey)
	rep.difficulty = diffKey
	rep.rate = rate
	local stageInfo = resolveStageForPlay(modRecord, manifest, song, diffEntry)
	rep.stageScene = { present = false, map = stageInfo.mapName, err = stageInfo.mapErr, cuesTotal = #stageInfo.cues }

	-- Require a real solo Speaker context. This is the supported match
	-- start path: the player entered the spot themselves and Afternight
	-- opened its solo selector (or marked the stage Singleplayer).
	local soloStage, soloErr, soloInfo = findSoloStageContext(refs)
	rep.soloStageInfo = soloInfo
	if soloStage == nil then
		rep.stage = "no-solo-stage"
		rep.err = soloErr
		M.lastReport = rep
		return rep
	end
	rep.soloStage = {
		stageIndex = soloStage.stageIndex,
		spot = soloStage.spot,
		side = soloStage.side,
		dist = soloStage.dist,
		singleplayerAttr = soloStage.singleplayerAttr,
		selectorSolo = soloStage.selectorSolo,
	}
	-- Capture the hologram's lobby transparency before loadSong/game logic
	-- hides it for the song; teardown must restore this value, not the
	-- mid-song one.
	local hologramBefore: any = nil
	pcall(function()
		local hol = soloStage.stage.Internals:FindFirstChild("Hologram")
		if hol ~= nil and hol:IsA("BasePart") then
			hologramBefore = hol.Transparency
		end
	end)

	-- Chart file: validate before mutating any game state.
	local chartRel = rawget(diffEntry, "chart")
	if not isSafeRel(chartRel) then
		rep.stage = "chart-path-invalid"
		rep.err = "unsafe chart path: " .. tostring(chartRel)
		M.lastReport = rep
		return rep
	end
	local okChartRead, chartJson = readWorkspaceText(joinPath(basePath, chartRel))
	if not okChartRead then
		rep.stage = "chart-read-failed"
		rep.err = chartJson
		M.lastReport = rep
		return rep
	end
	local okDec, decoded = decodeJson(chartJson)
	local decodedSong = okDec and type(decoded) == "table" and rawget(decoded, "song") or nil
	if not okDec or type(decodedSong) ~= "table" or type(rawget(decodedSong, "notes")) ~= "table" then
		rep.stage = "chart-invalid"
		rep.err = "chart must be a marker-free wrapper with song.notes"
		M.lastReport = rep
		return rep
	end
	if rawget(decoded, "codenameChart") == true or rawget(decodedSong, "codenameChart") == true then
		rep.stage = "chart-invalid"
		rep.err = "codenameChart marker present; imported charts must be marker-free"
		M.lastReport = rep
		return rep
	end
	local chartSource = buildChartSource(chartJson)
	if #chartSource >= MAX_SOURCE_CHARS then
		rep.stage = "chart-source-too-large"
		rep.err = "escaped chart Source is "
			.. tostring(#chartSource)
			.. " chars (limit "
			.. tostring(MAX_SOURCE_CHARS)
			.. ")"
		M.lastReport = rep
		return rep
	end
	rep.chartSourceChars = #chartSource
	local timeline, timelineInfo = extractTimeline(decoded)
	rep.timeline = timelineInfo

	local audioInfo, audioErr = buildAudioInfo(basePath, song, diffEntry)
	if audioInfo == nil then
		rep.stage = "audio-failed"
		rep.err = audioErr
		M.lastReport = rep
		return rep
	end
	local botSide = soloStage.side == "L" and "R" or "L"
	local opponentIcon = opponentIconMeta(basePath, song, diffEntry, botSide)
	rep.opponentIcon = opponentIcon ~= nil

	local ctx: any = {
		refs = refs,
		rep = rep,
		modName = modName,
		basePath = basePath,
		modRecord = modRecord,
		songArtist = rawget(song, "artist"),
		manifestIcons = rawget(manifest, "icons"),
		characterIcons = rawget(manifest, "characterIcons"),
		sections = decodedSong.notes,
		duetCam = false,
		phase = "preparing",
		alive = true,
		loadAttempted = false,
		loadingTouched = false,
		endedNaturally = false,
		settingsApplied = false,
		settingsRestored = false,
		savedSettings = nil,
		dataTable = refs.dataTable,
		prevStageRemote = rawget(refs.networkFunctions, "stageRemote"),
		soloStage = soloStage.stage,
		soloSide = soloStage.side,
		soloSpot = soloStage.spot,
		soloSpotInstance = soloStage.spotInstance,
		opponentIconMeta = opponentIcon,
		prevAudio = nil,
		registryKey = songKey .. "-" .. diffKey,
		chartMod = nil,
		holder = nil,
		reqPatched = false,
		requireWrapper = nil,
		prevRequire = nil,
		opponentSans = opponentIsSans(song, diffEntry),
		hudApi = nil,
		prevHudSettings = nil,
		hudSettingsPatched = false,
		stageSceneInfo = stageInfo,
		stageModel = nil,
		stageBgChanges = nil,
		stageGuiChanges = nil,
		stageCueObjects = nil,
		stageSyncFn = nil,
		stageCueError = nil,
		cueContainer = nil,
		stageFolder = nil,
		stageFolderCreated = false,
		stageClock0 = 0,
		cuesHidden = false,
		hologramBefore = hologramBefore,
		timeline = timeline,
		cleanupDone = {},
		teardownReport = {},
		counts = {
			eventsFired = 0,
			eventsFailed = 0,
			bpmNativeSkipped = 0,
			whitelistedNoop = 0,
			whitelistedSamples = {},
			unsupportedEvents = 0,
			unsupportedNames = {},
			oppHitApplied = 0,
			oppHitSkippedSans = 0,
			oppHitSkippedFloor = 0,
			oppHitFailed = 0,
			menuPersistenceWritesBlocked = 0,
		},
	}
	activeCtx = ctx
	M.playing = true

	local function abort(stage: string, err: any): any
		rep.stage = stage
		rep.err = tostring(err)
		ctx.phase = "cleaning"
		local teardown = doTeardown(ctx)
		rep.teardown = teardown
		if teardown.ok then
			activeCtx = nil
			M.playing = false
			if not suppressSelectorReopen and type(reopenSoloSelector) == "function" then
				local okReopen, errReopen = reopenSoloSelector(ctx)
				rep.reopenedSelector = okReopen
				if not okReopen then
					rep.reopenErr = errReopen
				end
			end
		else
			rep.stage = "cleanup-incomplete"
		end
		M.lastReport = rep
		return rep
	end

	-- Local-only guard first: nothing below may reach the network.
	if not installGuard() then
		return abort("guard-unavailable", guard.installError or "hookmetamethod/getnamecallmethod unavailable")
	end
	guard.active = true
	guard.blocked = 0
	guard.samples = {}
	local hiddenSelector, hideError = hideSongSelectorForPlay(ctx)
	if not hiddenSelector then
		return abort("selector-hide-failed", hideError or "selector hide failed")
	end

	-- Temporary settings, captured by loadSong's clone and restored
	-- immediately after loadSong returns (see below).
	do
		local dataTable = refs.dataTable
		ctx.savedSettings = {
			FakeOpponentInput = rawget(dataTable, "FakeOpponentInput"),
			DisableOpponentStrums = rawget(dataTable, "DisableOpponentStrums"),
			MedalAutoclip = rawget(dataTable, "MedalAutoclip"),
			AutomaticBotplay = rawget(dataTable, "AutomaticBotplay"),
			SVChanges = rawget(dataTable, "SVChanges"),
			OpponentIcon = rawget(dataTable, "OpponentIcon"),
			OpponentIconPack = rawget(dataTable, "OpponentIconPack"),
		}
		ctx.settingsApplied = true
		rawset(dataTable, "FakeOpponentInput", true)
		-- Show the bot side like native solo: opponent receptors/notes visible.
		rawset(dataTable, "DisableOpponentStrums", false)
		rawset(dataTable, "MedalAutoclip", false)
		rawset(dataTable, "AutomaticBotplay", false)
		rawset(dataTable, "SVChanges", true)
		if ctx.opponentIconMeta ~= nil then
			rawset(dataTable, "OpponentIcon", ctx.opponentIconMeta)
			rawset(dataTable, "OpponentIconPack", nil)
		end
	end

	-- Loading pre-flip with empty sides avoids the LoadingScreen overhead
	-- InvokeServer for each side.
	do
		ctx.loadingTouched = true
		local okPre, errPre = atGameIdentity(function()
			return rawget(refs.env, "enterLoadingState")({
				Sides = { L = {}, R = {} },
				PlayerAmmo = { L = 0, R = 0 },
				IsSolo = soloStage.singleplayerAttr == true,
				Mod = rep.modTitle,
				Song = rep.songName,
				Difficulty = diffKey,
				Rate = rate,
			})
		end)
		if not okPre then
			restoreTempSettings(ctx)
			return abort("loading-preflip-failed", errPre)
		end
	end

	-- Temporary package under ReplicatedStorage.
	do
		local rs = game:GetService("ReplicatedStorage")
		local old = rs:FindFirstChild("PFNCustomSongs_Play")
		if old ~= nil then
			pcall(function()
				old:Destroy()
			end)
		end
		local holder = Instance.new("Folder")
		holder.Name = "PFNCustomSongs_Play"
		ctx.holder = holder
		local chartMod = Instance.new("ModuleScript")
		chartMod.Name = diffKey
		ctx.chartMod = chartMod
		local okSrc, errSrc = pcall(function()
			chartMod.Source = chartSource
		end)
		if not okSrc then
			return abort("chart-source-failed", errSrc)
		end
		chartMod.Parent = holder
		local songFolder = Instance.new("Folder")
		songFolder.Name = songKey
		songFolder:SetAttribute("DisplayName", rep.songName)
		songFolder.Parent = holder
		local modFolder = Instance.new("Folder")
		modFolder.Name = modName
		modFolder.Parent = holder
		holder.Parent = rs
		ctx.songFolder = songFolder
		ctx.modFolder = modFolder
		-- No executor-side require probe here: in Frost even `return 42`
		-- fails to require a newly created ModuleScript from the executor
		-- thread. The Client-side require-wrap below is the intended path
		-- (and logs its calls into rep.requireCalls).
	end

	-- Narrow require patch: only this chart ModuleScript is substituted.
	do
		-- Patch the exact environment loadSong uses (fresh via getfenv);
		-- a cached getsenv table can go stale across respawns.
		local env = refs.env
		local okFenv, fenv = pcall(getfenv, refs.loadSong)
		if okFenv and type(fenv) == "table" then
			env = fenv
		end
		ctx.requireEnv = env
		local prev = rawget(env, "require")
		-- Preserve nil exactly: env.require may inherit the normal global via
		-- its metatable, and writing globalRequire back would leak our patch.
		ctx.prevRequire = prev
		local baseReq = prev or globalRequire
		local chartMod = ctx.chartMod
		rep.requireCalls = {}
		local wrapper = function(mod: any, ...)
			local entry: any = {
				matched = mod == chartMod,
				modType = type(mod),
			}
			pcall(function()
				entry.identity = getthreadidentityFn()
			end)
			pcall(function()
				entry.modPath = mod:GetFullName()
			end)
			pcall(function()
				table.insert(rep.requireCalls, entry)
			end)
			if mod == chartMod then
				return chartJson
			end
			return baseReq(mod, ...)
		end
		ctx.requireWrapper = wrapper
		local okPatch = pcall(function()
			rawset(env, "require", wrapper)
		end)
		ctx.reqPatched = okPatch and rawget(env, "require") == wrapper
		if not ctx.reqPatched then
			return abort("require-patch-failed", "could not patch client env.require")
		end
	end

	-- Registry audio for this load only (cleared in teardown).
	do
		local installed = modRecord
		local songs = rawget(installed.entry, "Songs")
		local entry = rawget(songs, ctx.registryKey)
		if type(entry) ~= "table" then
			return abort("registry-entry-missing", ctx.registryKey)
		end
		ctx.prevAudio = rawget(entry, "Audio")
		rawset(entry, "Audio", audioInfo)
	end

	local okCountdown, errCountdown = installCountdownAssets(ctx, basePath, manifest)
	rep.countdownInstalled = okCountdown
	if not okCountdown then
		return abort("countdown-assets-failed", errCountdown)
	end

	rep.stage = "loading"
	do
		local pkg = {
			Chart = ctx.chartMod,
			Song = ctx.songFolder,
			Mod = ctx.modFolder,
			ModchartsEnabled = false,
			GimmicksEnabled = false,
		}
		ctx.loadAttempted = true
		local playersTable: any = { L = {}, R = {} }
		local localPlayer = game:GetService("Players").LocalPlayer
		if localPlayer ~= nil and (soloStage.side == "L" or soloStage.side == "R") then
			playersTable[soloStage.side][1] = localPlayer
		end
		-- Load trace: records how far loadSong gets before returning/aborting.
		local loadTrace: any = {}
		local traceDone = false
		local traceStart = os.clock()
		local lastTraceKey = ""
		local loadingLabel: any = nil
		pcall(function()
			loadingLabel = localPlayer.PlayerGui.Main.Loading:FindFirstChild("LoadingLabel")
		end)
		local function traceSample(tag: string)
			local sp = rawget(refs.globals, "songPlayer")
			local sample: any = {
				tag = tag,
				t = math.floor((os.clock() - traceStart) * 1000),
				inSong = rawget(refs.state, "inSong"),
				loadedSong = rawget(refs.state, "loadedSong"),
				stageRemote = rawget(refs.networkFunctions, "stageRemote") ~= nil,
				hasSongData = rawget(refs.globals, "songData") ~= nil,
				hasRawSong = rawget(refs.globals, "rawSong") ~= nil,
				timeLength = type(sp) == "table" and rawget(sp, "timeLength") or nil,
				paused = type(sp) == "table" and rawget(sp, "paused") or nil,
				unspawned = countKeys(rawget(refs.globals, "UnspawnedNotes")),
				notes = countKeys(rawget(refs.globals, "Notes")),
				strums = countKeys(rawget(refs.globals, "Strums")),
				hudSettings = type(rawget(rawget(refs.globals, "HUDApi") or {}, "Settings")),
				loadingText = loadingLabel ~= nil and tostring(loadingLabel.Text) or "",
			}
			local key = table.concat({
				tostring(sample.inSong),
				tostring(sample.loadedSong),
				tostring(sample.stageRemote),
				tostring(sample.hasSongData),
				tostring(sample.hasRawSong),
				tostring(sample.timeLength),
				tostring(sample.paused),
				tostring(sample.unspawned),
				tostring(sample.notes),
				tostring(sample.strums),
				sample.loadingText,
			}, "|")
			if key ~= lastTraceKey then
				lastTraceKey = key
				table.insert(loadTrace, sample)
			end
		end
		traceSample("before")
		task.spawn(function()
			while not traceDone and #loadTrace <= 300 do
				traceSample("poll")
				task.wait(0.01)
			end
		end)
		local okLoad, errLoad = atGameIdentity(function()
			return refs.loadSong(
				pkg,
				soloStage.side,
				rate,
				soloStage.stage,
				{ L = {}, R = {} },
				0,
				playersTable,
				nil,
				nil
			)
		end)
		traceDone = true
		traceSample("after")
		rep.loadTrace = loadTrace
		-- Settings were only needed for loadSong's clone above.
		restoreTempSettings(ctx)
		rep.load_ok = okLoad
		if not okLoad then
			return abort("load-failed", errLoad)
		end
		rep.load_inSong = rawget(refs.state, "inSong")
		rep.load_loadedSong = rawget(refs.state, "loadedSong")
		rep.stageRemoteAfterLoad = rawget(refs.networkFunctions, "stageRemote") ~= nil
		if rep.load_inSong ~= true then
			return abort(
				"load-aborted",
				"loadSong returned without an error but inSong=false; Afternight took its internal abruptGameEnd path"
			)
		end
	end

	-- Custom 3D stage + cinematic cues beside the native stage. Purely
	-- cosmetic: any failure leaves the native solo stage untouched.
	local okStage, errStage = pcall(presentCustomStage, ctx)
	if not okStage then
		rep.stageScene = { present = false, error = tostring(errStage) }
	end

	-- loadSong set stageRemote from the solo stage's Hits remote. Keep it
	-- for this run: the stage context (cameras/bot) needs it, and the
	-- active namecall guard blocks/counts any FireServer/InvokeServer
	-- attempts (including SongLoaded/SongStarted) instead of sending them.
	rep.stageRemoteKeptForRun = rawget(refs.networkFunctions, "stageRemote") ~= nil
	-- The local LoadSong route can leave BaseHUD.Settings unset before the
	-- Start listener calls SetVisibility. Preserve the prior value and provide
	-- a shallow snapshot of live settings for this run when that happens.
	do
		local hudApi = rawget(refs.globals, "HUDApi")
		rep.hudSettingsBeforeStart = type(hudApi) == "table" and type(rawget(hudApi, "Settings")) or "unavailable"
		if type(hudApi) == "table" and type(rawget(hudApi, "Settings")) ~= "table" then
			ctx.hudApi = hudApi
			ctx.prevHudSettings = rawget(hudApi, "Settings")
			ctx.hudSettingsPatched = true
			rawset(hudApi, "Settings", table.clone(refs.dataTable))
			rep.hudSettingsFallback = true
		end
	end

	local startFn = rawget(rawget(refs.networkFunctions, "remoteListen"), "Start")
	if type(startFn) ~= "function" then
		return abort("no-start-listener", "NetworkFunctions.remoteListen.Start missing")
	end
	rep.stage = "starting"
	local okStart, errStart = atGameIdentity(function()
		return startFn(0)
	end)
	rep.start_ok = okStart
	if not okStart then
		return abort("start-failed", errStart)
	end
	rep.start_loadedSong = rawget(refs.state, "loadedSong")

	ctx.phase = "playing"
	local presented, presentationErr = pcall(presentSolo, ctx)
	if not presented then
		rep.presentationError = tostring(presentationErr)
		rep.soloBoard = rep.soloBoard or "unavailable"
	end
	task.spawn(schedulerLoop, ctx)
	task.spawn(watcherLoop, ctx)

	rep.stage = "playing"
	rep.ok = true
	M.lastReport = rep
	return rep
end

-- ---------------------------------------------------------------------------
-- Install / uninstall
-- ---------------------------------------------------------------------------

local function removeValue(list: any, value: any): boolean
	if type(list) ~= "table" then
		return false
	end
	for i, v in ipairs(list) do
		if v == value then
			table.remove(list, i)
			return true
		end
	end
	return false
end

function M.install(opts: any)
	opts = opts or {}
	local basePath = tostring(opts.basePath or DEFAULT_BASE_PATH)
	local modName = tostring(opts.modName or DEFAULT_MOD_NAME)
	local stageMapsPath = tostring(opts.stageMapsPath or siblingStageMapsPath(basePath))
	if not isSafeRel(stageMapsPath) then
		stageMapsPath = siblingStageMapsPath(basePath)
	end
	local rep: any = { stage = "install", ok = false }
	if type(M._installedMods) == "table" and M._installedMods[modName] ~= nil then
		M._installed = M._installedMods[modName]
		M._basePath = basePath
		M._modName = modName
		rep.stage = "already-installed"
		rep.ok = true
		rep.modName = modName
		rep.basePath = basePath
		rep.songCount = #(M._installedMods[modName].songTables or {})
		M.lastReport = rep
		return rep
	end
	if activeCtx ~= nil then
		rep.stage = "already-playing"
		M.lastReport = rep
		return rep
	end
	if not isSafeRel(basePath) then
		rep.stage = "bad-base-path"
		rep.err = "basePath must be a safe executor-relative folder path"
		M.lastReport = rep
		return rep
	end
	if string.match(modName, "^[%w_%-]+$") == nil then
		rep.stage = "bad-mod-name"
		M.lastReport = rep
		return rep
	end
	local prevBasePath, prevModName = M._basePath, M._modName
	M._basePath = basePath
	M._modName = modName

	local okPf, pf = preflightImpl(basePath, modName, true)
	rep.gates = pf.gates
	rep.pools_before = pf.pools
	if not okPf then
		M._basePath, M._modName = prevBasePath, prevModName
		rep.stage = pf.stage
		rep.errors = pf.errors
		M.lastReport = rep
		return rep
	end
	local refs = M._refs
	local manifest = loadManifest(basePath)

	-- Difficulty types first (renderDiffs needs them registered).
	do
		local songs = rawget(manifest, "songs")
		for _, song in ipairs(songs) do
			if type(song) == "table" then
				local diffs = rawget(song, "difficulties")
				if type(diffs) == "table" then
					for _, d in ipairs(diffs) do
						if type(d) == "table" then
							local key = canonicalDiffName(refs, d)
							local okDiff, diffStatus = ensureDifficultyType(refs, key)
							if not okDiff then
								rep.stage = "difficulty-failed"
								rep.err = diffStatus
								M.lastReport = rep
								return rep
							end
						end
					end
				end
			end
		end
	end

	local songIds = refs.songIds
	local prevEntry = rawget(songIds, modName)
	local entry = buildRegistryEntry(refs, manifest)
	local importColor = ColorSequence.new(Color3.fromRGB(255, 170, 0))
	rawset(songIds, modName, entry)

	if not installFirePatch(refs) then
		rawset(songIds, modName, prevEntry)
		rep.stage = "firepatch-failed"
		M.lastReport = rep
		return rep
	end

	-- Native selector preview: when a difficulty is selected, SongSelectV2
	-- reads category.dataPath.Songs[displayName .. "-" .. diff].Audio and
	-- loads it into its separate local SongPreview player. Attach the same
	-- local Content audio used for Play so browsing previews the imported
	-- song without any server Play/LoadSong call. A missing preview file is
	-- recorded but does not fail install.
	do
		local previewOk = 0
		local previewFailed: { string } = {}
		local songs = rawget(manifest, "songs")
		if type(songs) == "table" then
			for i, song in ipairs(songs) do
				if type(song) == "table" then
					local id = songIdOf(song, i)
					local diffs = rawget(song, "difficulties")
					if type(diffs) == "table" then
						for _, d in ipairs(diffs) do
							if type(d) == "table" then
								local key = canonicalDiffName(refs, d)
								local reg = rawget(entry.Songs, id .. "-" .. key)
								if type(reg) == "table" then
									local audioInfo, audioErr = buildAudioInfo(basePath, song, d)
									if audioInfo ~= nil then
										rawset(reg, "Audio", audioInfo)
										previewOk += 1
									else
										table.insert(previewFailed, id .. "-" .. key .. ": " .. tostring(audioErr))
									end
								end
							end
						end
					end
				end
			end
		end
		rep.previewAudio = { ok = previewOk, failed = previewFailed }
	end

	local selector = refs.selector
	local previousCategory = rawget(selector, "curCat")
	local categoryIcon = loadCategoryIcon(basePath, manifest)
	local catSongs: { any } = {}
	do
		local songs = rawget(manifest, "songs")
		for i, song in ipairs(songs) do
			if type(song) == "table" then
				local diffState: any = {}
				local diffs = rawget(song, "difficulties")
				if type(diffs) == "table" then
					for _, d in ipairs(diffs) do
						if type(d) == "table" then
							local key = canonicalDiffName(refs, d)
							local stats = rawget(d, "stats")
							local hasEvents = (type(stats) == "table" and (tonumber(rawget(stats, "events")) or 0) > 0)
								or (type(rawget(d, "eventReport")) == "table" and #rawget(d, "eventReport") > 0)
							local durationMs = type(stats) == "table" and tonumber(rawget(stats, "durationMs")) or nil
							diffState[key] = {
								name = key,
								BPM = tonumber(rawget(d, "bpm")) or tonumber(rawget(song, "bpm")),
								Keycount = 4,
								Rating = { L = "N/A", R = "N/A" },
								HasEvents = hasEvents,
								HasGimmicks = false,
								HasModchart = false,
								HasCopyright = false,
								AudioLength = durationMs ~= nil and durationMs / 1000 or nil,
								credits = tostring(rawget(manifest, "artist") or ""),
							}
						end
					end
				end
				local displayName = tostring(rawget(song, "title") or songIdOf(song, i))
				local firstDiff = type(diffs) == "table" and diffs[1] or nil
				table.insert(catSongs, {
					name = displayName,
					pfnId = songIdOf(song, i),
					diffs = diffState,
					credits = tostring(rawget(manifest, "artist") or ""),
					color = importColor,
					prefix = "",
					icon = loadSongIcon(basePath, song, firstDiff, categoryIcon),
				})
			end
		end
	end

	local catState: any = {
		name = modName,
		displayName = tostring(rawget(manifest, "title") or "PFN Custom Songs") .. " (Local)",
		songs = catSongs,
		icon = categoryIcon,
		credits = tostring(rawget(manifest, "artist") or "Local import"),
		color = importColor,
		prefix = "",
		weeks = {},
		isFolder = false,
		showFCIcon = false,
		lockedFolder = false,
		displayWeeks = false,
		alwaysVisible = false,
		alphabeticalSort = false,
		dataPath = entry,
	}
	local okCat, catResult = pcall(function()
		return selector:addCategory(catState)
	end)
	if not okCat or type(catResult) ~= "table" then
		restoreFirePatch()
		rawset(songIds, modName, prevEntry)
		rep.stage = "addCategory-failed"
		rep.err = tostring(catResult)
		M.lastReport = rep
		return rep
	end

	if type(M._installedMods) ~= "table" then
		M._installedMods = {}
	end
	M._installed = {
		refs = refs,
		entry = entry,
		prevEntry = prevEntry,
		category = catResult,
		songTables = catSongs,
		previousCategory = previousCategory,
		basePath = basePath,
		modName = modName,
		stageMapsPath = stageMapsPath,
	}
	M._installedMods[modName] = M._installed
	rep.stage = "installed"
	rep.ok = true
	rep.modName = modName
	rep.basePath = basePath
	rep.stageMapsPath = stageMapsPath
	rep.songCount = #catSongs
	rep.normalDifficultyKey = canonicalNormalKey(refs)
	M.lastReport = rep
	return rep
end

function M.uninstall(opts: any)
	local rep: any = { stage = "uninstall", ok = false, steps = {} }
	if type(M._installedMods) ~= "table" then
		M._installedMods = {}
	end
	if M._installed ~= nil and M._installedMods[M._installed.modName] == nil then
		M._installedMods[M._installed.modName] = M._installed
	end
	local optsTable: any = type(opts) == "table" and opts or {}
	local wantName = (type(opts) == "string" and opts) or optsTable.modName or optsTable.mod or nil
	local wantAll = wantName == nil
	local targets: { any } = {}
	if wantAll then
		for _, rec in pairs(M._installedMods) do
			table.insert(targets, rec)
		end
		table.sort(targets, function(a: any, b: any): boolean
			return a.modName < b.modName
		end)
	else
		local rec = M._installedMods[tostring(wantName)]
		if rec ~= nil then
			table.insert(targets, rec)
		end
	end
	if #targets == 0 then
		rep.stage = "not-installed"
		rep.ok = true
		M.lastReport = rep
		return rep
	end
	if not wantAll then
		rep.modName = targets[1].modName
	end
	local installed = targets[1]
	if activeCtx ~= nil and (wantAll or activeCtx.modName == installed.modName) then
		suppressSelectorReopen = true
		local stopRep = M.stop()
		suppressSelectorReopen = false
		rep.stop = stopRep
		if not stopRep.ok then
			rep.stage = "cleanup-incomplete"
			rep.err = "stop() did not finish; retry uninstall()"
			M.lastReport = rep
			return rep
		end
	end
	local refs = installed.refs or M._refs
	local allOk = true
	local function step(name: string, fn: any)
		local ok, err = pcall(fn)
		if ok then
			rep.steps[name] = "ok"
		else
			rep.steps[name] = "FAIL: " .. tostring(err)
			allOk = false
		end
	end

	for _, installed in ipairs(targets) do
		step("category:" .. installed.modName, function()
			local selector = refs.selector
			local cat = installed.category
			local curSong = rawget(selector, "curSong")
			if type(curSong) == "table" and rawget(curSong, "category") == cat then
				local deselect = selector.deselectSong
				if type(deselect) == "function" then
					selector:deselectSong()
				end
			end
			local wasCurrent = rawget(selector, "curCat") == cat
			removeValue(rawget(selector, "categories"), cat)
			removeValue(rawget(selector, "mods"), cat)
			removeValue(rawget(selector, "folders"), cat)
			for _, songTable in ipairs(installed.songTables) do
				removeValue(rawget(selector, "songs"), songTable)
			end
			if wasCurrent then
				local previous = installed.previousCategory
				local categories = rawget(selector, "categories")
				local previousStillPresent = type(categories) == "table"
					and type(previous) == "table"
					and table.find(categories, previous) ~= nil
				if previousStillPresent then
					local selectCategory = selector.selectCategory
					if type(selectCategory) == "function" then
						selectCategory(selector, previous)
					end
				else
					rawset(selector, "curCat", nil)
					local songScroll = rawget(selector, "songScroll")
					if type(songScroll) == "table" and type(songScroll.setItems) == "function" then
						songScroll:setItems({})
					end
				end
			end
			rawset(selector, "curDiff", nil)
			pcall(function()
				selector:renderMods()
			end)
		end)
		step("registry:" .. installed.modName, function()
			local songIds = refs.songIds
			if rawget(songIds, installed.modName) == installed.entry then
				rawset(songIds, installed.modName, installed.prevEntry)
			end
		end)
	end
	local remainingCount = 0
	for _ in pairs(M._installedMods) do
		remainingCount += 1
	end
	remainingCount -= #targets
	step("fireServer", function()
		if remainingCount > 0 then
			return
		end
		if not restoreFirePatch() then
			error("fireServer wrapper was superseded or could not be restored")
		end
	end)
	step("namecall-guard", function()
		if guard.installed and not restoreGuard() then
			error("namecall guard could not be restored")
		end
	end)
	step("global-slot", function()
		if remainingCount > 0 then
			return
		end
		if executor[GLOBAL_KEY] == M then
			executor[GLOBAL_KEY] = nil
		end
	end)

	rep.ok = allOk
	if allOk then
		for _, target in ipairs(targets) do
			M._installedMods[target.modName] = nil
		end
		local remaining: any = nil
		for _, rec in pairs(M._installedMods) do
			remaining = rec
			break
		end
		if remaining ~= nil then
			M._installed = remaining
			M._basePath = remaining.basePath
			M._modName = remaining.modName
			rep.stage = "uninstalled-partial"
			rep.remainingMod = remaining.modName
		else
			M._installed = nil
			M._refs = nil
			rep.stage = "uninstalled"
		end
		rep.note = "An added difficulty type (if any) stays registered in the selector; there is no removal API."
	else
		rep.stage = "cleanup-incomplete"
		rep.err = "one or more uninstall steps failed; retry uninstall()"
	end
	M.lastReport = rep
	return rep
end

function M.preflight()
	local ok, rep = preflightImpl(M._basePath, M._modName)
	M.lastReport = rep
	return ok, rep
end

local function installedModRecords(): { any }
	local records: { any } = {}
	if type(M._installedMods) == "table" then
		for _, rec in pairs(M._installedMods) do
			table.insert(records, rec)
		end
	end
	table.sort(records, function(a: any, b: any): boolean
		return a.modName < b.modName
	end)
	return records
end

local function findInstalledModForSong(songQuery: any): any
	for _, rec in ipairs(installedModRecords()) do
		local manifest = loadManifest(rec.basePath)
		if manifest ~= nil then
			local song = findSong(manifest, songQuery)
			if song ~= nil then
				return rec
			end
		end
	end
	return nil
end

function M.play(songQuery: any, opts: any)
	opts = opts or {}
	local diffArg = opts.difficulty or opts.diff
	local rateArg = opts.rate
	local namedMod = opts.modName or opts.mod
	if namedMod ~= nil then
		return startLocalPlay(tostring(namedMod), songQuery, diffArg, rateArg)
	end
	local rec = findInstalledModForSong(songQuery)
	if rec == nil and (type(M._installedMods) ~= "table" or M._installedMods[DEFAULT_MOD_NAME] == nil) then
		M.install({ basePath = DEFAULT_BASE_PATH, modName = DEFAULT_MOD_NAME })
		rec = findInstalledModForSong(songQuery)
	end
	if rec == nil then
		rec = M._installedMods ~= nil and M._installedMods[M._modName] or nil
	end
	if rec == nil then
		M.install({ basePath = M._basePath, modName = M._modName })
		rec = M._installedMods[M._modName]
	end
	if rec == nil then
		return startLocalPlay(M._modName, songQuery, diffArg, rateArg)
	end
	return startLocalPlay(rec.modName, songQuery, diffArg, rateArg)
end

function M.soloStage()
	local refs = M._refs
	if type(refs) ~= "table" then
		local resolved, err = resolveLocators()
		if resolved == nil then
			return { ok = false, error = err }
		end
		refs = resolved
	end
	local ctx, ctxErr, info = findSoloStageContext(refs)
	return {
		ok = ctx ~= nil,
		error = ctxErr,
		info = info,
		context = ctx ~= nil and {
			stageIndex = ctx.stageIndex,
			spot = ctx.spot,
			side = ctx.side,
			dist = ctx.dist,
			singleplayerAttr = ctx.singleplayerAttr,
			selectorSolo = ctx.selectorSolo,
		} or nil,
	}
end

function M.status()
	local mods: { any } = {}
	for _, rec in ipairs(installedModRecords()) do
		table.insert(mods, {
			modName = rec.modName,
			basePath = rec.basePath,
			songCount = type(rec.songTables) == "table" and #rec.songTables or nil,
		})
	end
	return {
		version = M.VERSION,
		installed = #mods > 0,
		mods = mods,
		playing = activeCtx ~= nil,
		phase = activeCtx ~= nil and activeCtx.phase or "idle",
		modName = activeCtx ~= nil and activeCtx.modName or M._modName,
		basePath = activeCtx ~= nil and activeCtx.basePath or M._basePath,
		guard = { installed = guard.installed, active = guard.active, blocked = guard.blocked, samples = guard.samples },
		fireServer = {
			installed = firePatch.installed,
			swallowedPick = firePatch.swallowedPick,
			localPlay = firePatch.localPlay,
			blockedDuringRun = firePatch.blockedDuringRun,
			samples = firePatch.samples,
		},
		counts = activeCtx ~= nil and activeCtx.counts or nil,
		lastReport = M.lastReport,
	}
end

function M.listSongs()
	local out: { any } = {}
	local records = installedModRecords()
	if #records == 0 then
		records = { { modName = M._modName, basePath = M._basePath } }
	end
	for _, rec in ipairs(records) do
		local manifest, err = loadManifest(rec.basePath)
		if manifest == nil then
			return { ok = false, error = err }
		end
		for i, song in ipairs(rawget(manifest, "songs")) do
			if type(song) == "table" then
				local diffs: { any } = {}
				local rawDiffs = rawget(song, "difficulties")
				if type(rawDiffs) == "table" then
					for _, d in ipairs(rawDiffs) do
						if type(d) == "table" then
							table.insert(diffs, tostring(rawget(d, "id") or rawget(d, "name") or "?"))
						end
					end
				end
				table.insert(out, {
					modName = rec.modName,
					basePath = rec.basePath,
					id = songIdOf(song, i),
					title = tostring(rawget(song, "title") or ""),
					bpm = tonumber(rawget(song, "bpm")),
					difficulties = diffs,
				})
			end
		end
	end
	return { ok = true, count = #out, songs = out }
end

-- Idempotent re-execution: clean up a previous instance's hooks/category
-- before this new instance is used.
do
	local prev: any = nil
	pcall(function()
		prev = executor[GLOBAL_KEY]
	end)
	if type(prev) == "table" and prev ~= M and type(prev.uninstall) == "function" then
		local okPrev, resPrev = pcall(prev.uninstall)
		M._reexecCleanup = {
			ok = okPrev and type(resPrev) == "table" and rawget(resPrev, "ok") == true,
			stage = type(resPrev) == "table" and tostring(rawget(resPrev, "stage")) or tostring(resPrev),
		}
	end
	pcall(function()
		executor[GLOBAL_KEY] = M
	end)
end

return M
