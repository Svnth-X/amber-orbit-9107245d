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
	VERSION = "1.7.0",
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

-- game:GetObjects (LoadLocalAsset) requires RobloxScript capability, so a
-- song started from the game UI (identity 2) cannot load a stage model on
-- that thread. Temporarily switch to the executor identity for map loading.
local ASSET_IDENTITY = 8
if type(getthreadidentityFn) == "function" then
	local okId, id = pcall(getthreadidentityFn)
	if okId and type(id) == "number" and id >= 3 then
		ASSET_IDENTITY = id
	end
end

local function atAssetIdentity(fn: any): (boolean, any)
	if type(setthreadidentityFn) ~= "function" then
		return pcall(fn)
	end
	local before: any = nil
	if type(getthreadidentityFn) == "function" then
		local okGet, v = pcall(getthreadidentityFn)
		if okGet and type(v) == "number" then
			before = v
		end
	end
	if before == ASSET_IDENTITY then
		return pcall(fn)
	end
	local okSet = pcall(setthreadidentityFn, ASSET_IDENTITY)
	if not okSet then
		return pcall(fn)
	end
	local ok, res = pcall(fn)
	if before ~= nil then
		pcall(setthreadidentityFn, before)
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

local NATIVE_COUNTDOWN = "Friday Night Funkin'"

-- A difficulty override replaces song metadata, including an explicit source-default choice.
local function resolveCountdownChoice(song: any, manifest: any, difficulty: any?): (string, any)
	local diffCd = type(difficulty) == "table" and rawget(difficulty, "countdown") or nil
	local songCd = if type(diffCd) == "table" then diffCd
		else type(song) == "table" and rawget(song, "countdown") or nil
	if type(songCd) == "table" then
		if rawget(songCd, "skip") == true then
			return "skip", songCd
		end
		if
			type(rawget(songCd, "sounds")) == "table"
			or rawget(songCd, "atlas") ~= nil
			or type(rawget(songCd, "steps")) == "table"
		then
			return "custom", songCd
		end
	end
	local modCd = type(manifest) == "table" and rawget(manifest, "countdown") or nil
	if type(modCd) == "table" and (type(rawget(modCd, "sounds")) == "table" or rawget(modCd, "atlas") ~= nil
		or type(rawget(modCd, "steps")) == "table") then
		return "custom", modCd
	end
	return "native", nil
end

local function countdownRegistryFields(kind: string): (boolean, string?)
	if kind == "skip" then
		return true, nil
	elseif kind == "custom" then
		return false, "PFNCountdown"
	end
	return false, NATIVE_COUNTDOWN
end

local function difficultyDisplay(song: any, difficulty: any): (any, any)
	local title = rawget(difficulty, "title")
	local artist = rawget(difficulty, "artist")
	return if type(title) == "string" and title ~= "" then title else rawget(song, "title"),
		if type(artist) == "string" and artist ~= "" then artist else rawget(song, "artist")
end

local function buildRegistryEntry(refs: any, manifest: any): any
	local entry: any = {
		Songs = {},
		Metadata = {
			SkipCountdown = false,
			Countdown = NATIVE_COUNTDOWN,
		},
		__pfnOwned = true,
	}
	local anyCustom = false
	local songs = rawget(manifest, "songs")
	for i, song in ipairs(songs) do
		if type(song) == "table" then
			local id = songIdOf(song, i)
			local countdownKind = resolveCountdownChoice(song, manifest)
			local skipCd, countdownName = countdownRegistryFields(countdownKind)
			if countdownKind == "custom" then
				anyCustom = true
			end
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
				SkipCountdown = skipCd,
				Countdown = countdownName,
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
						local diffKind = resolveCountdownChoice(song, manifest, d)
						local diffSkip, diffCountdown = countdownRegistryFields(diffKind)
						if diffKind == "custom" then anyCustom = true end
						local diffEntry: any = {
							SkipCountdown = diffSkip,
							Countdown = diffCountdown,
						}
						for _, name in ipairs(names) do
							local diffKey = name .. "-" .. key
							if rawget(entry.Songs, diffKey) == nil then
								rawset(entry.Songs, diffKey, diffEntry)
							end
						end
						local diffTitle = rawget(d, "title")
						if type(diffTitle) == "string" and diffTitle ~= "" then
							local alias = diffTitle .. "-" .. key
							if rawget(entry.Songs, alias) == nil then rawset(entry.Songs, alias, diffEntry) end
						end
					end
				end
			end
		end
	end
	if anyCustom then
		entry.Metadata.SkipCountdown = false
		entry.Metadata.Countdown = "PFNCountdown"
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

local function siblingPilotPath(basePath: string): string
	local parent = string.match(basePath, "^(.*)/[^/]+$")
	if parent ~= nil and parent ~= "" then
		return parent .. "/pilot"
	end
	return "pilot"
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
		for cueIndex, cue in ipairs(rawCues) do
			if type(cue) == "table" then
				local kind = rawget(cue, "kind")
				local t0 = tonumber(rawget(cue, "time"))
				local t1 = tonumber(rawget(cue, "end"))
				if (kind == "image" or kind == "video" or kind == "sound") and t0 ~= nil and t1 ~= nil and t1 > t0 and isSafeRel(rawget(cue, "path")) then
					local preRoll = rawget(cue, "preRoll") == true
					local postRoll = tonumber(rawget(cue, "postRoll")) or 0
					if postRoll ~= postRoll or math.abs(postRoll) == math.huge then postRoll = 0 end
					local rect: any = nil
					local rawRect = rawget(cue, "rect")
					if type(rawRect) == "table" then
						local r1, r2, r3, r4 = tonumber(rawRect[1]), tonumber(rawRect[2]), tonumber(rawRect[3]), tonumber(rawRect[4])
						if r1 and r2 and r3 and r4 and r3 > 0 and r4 > 0 then
							rect = { r1, r2, r3, r4 }
						end
					end
					local sheet: any = nil
					local rawSheet = rawget(cue, "sheet")
					if kind == "image" and type(rawSheet) == "table" then
						local w, h, cols, count = tonumber(rawSheet[1]), tonumber(rawSheet[2]), tonumber(rawSheet[3]), tonumber(rawSheet[4])
						if w and h and cols and count and w >= 1 and h >= 1 and cols >= 1 and count >= 1
							and w <= 4096 and h <= 4096 and count <= 4096 then
							sheet = {math.floor(w), math.floor(h), math.floor(cols), math.floor(count)}
						end
					end
					table.insert(cues, {
						order = cueIndex,
						t0 = t0,
						t1 = t1,
						kind = kind,
						path = rawget(cue, "path"),
						cutscene = rawget(cue, "cutscene"),
						preRoll = preRoll,
						postRoll = math.clamp(postRoll, 0, 30000),
						playbackOrigin = tonumber(rawget(cue, "playbackOrigin")) or t0,
						composition = if rawget(cue, "composition") == "background" then "background" else "overlay",
						titleCard = rawget(cue, "titleCard") == true,
						loop = rawget(cue, "loop") == true,
						sheet = sheet,
						fps = math.clamp(tonumber(rawget(cue, "fps")) or 24, 0.01, 240),
						frame = tonumber(rawget(cue, "frame")),
						opacity = math.clamp(tonumber(rawget(cue, "opacity")) or 1, 0, 1),
						fadeIn = tonumber(rawget(cue, "fadeIn")),
						fadeOut = tonumber(rawget(cue, "fadeOut")),
						stretch = rawget(cue, "stretch") == true,
						rate = tonumber(rawget(cue, "rate")) or 1,
						muted = rawget(cue, "muted") == true,
						motion = rawget(cue, "motion") == true,
						volume = tonumber(rawget(cue, "volume")),
						rect = rect,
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
		return if a.t0 == b.t0 then a.order < b.order else a.t0 < b.t0
	end)
	local preRollCue: any = nil
	for _, cue in ipairs(cues) do
		if cue.preRoll and cue.kind == "video" and type(cue.cutscene) == "string" and isSafeRel(cue.cutscene) then
			preRollCue = cue
			break
		end
	end
	return { cues = cues, prerollMax = prerollMax, preRollCue = preRollCue }
end

local function pilotSongMatch(manifest: any, song: any, diffEntry: any): boolean
	local flag: any = nil
	if diffEntry ~= nil then
		flag = rawget(diffEntry, "pilot")
	end
	if flag == false then
		return false
	end
	if flag == true or type(flag) == "table" then
		return true
	end
	local packId = string.lower(tostring(rawget(manifest, "id") or ""))
	local songId = string.lower(tostring(rawget(song, "id") or ""))
	return packId == "gameoverse" and songId == "game-guardians"
end

local function normalizePilotCutscene(raw: any): (any, string?)
	if type(raw) ~= "table" then
		return nil, "pilot cutscene manifest is not an object"
	end
	if rawget(raw, "version") ~= 1 then
		return nil, "pilot cutscene version must be 1"
	end
	local fps = tonumber(rawget(raw, "fps"))
	local durationMs = tonumber(rawget(raw, "durationMs"))
	local frameCount = tonumber(rawget(raw, "frameCount"))
	local cols = tonumber(rawget(raw, "cols"))
	local rows = tonumber(rawget(raw, "rows"))
	if
		fps == nil
		or fps <= 0
		or durationMs == nil
		or durationMs <= 0
		or frameCount == nil
		or frameCount <= 0
		or cols == nil
		or cols <= 0
		or rows == nil
		or rows <= 0
	then
		return nil, "pilot cutscene timing invalid"
	end
	local frameSize = rawget(raw, "frameSize")
	if type(frameSize) ~= "table" then
		return nil, "pilot cutscene frame size missing"
	end
	local fw = tonumber(frameSize[1])
	local fh = tonumber(frameSize[2])
	if fw == nil or fh == nil or fw <= 0 or fh <= 0 then
		return nil, "pilot cutscene frame size invalid"
	end
	local rawPages = rawget(raw, "pages")
	if type(rawPages) ~= "table" then
		return nil, "pilot cutscene pages missing"
	end
	local expectedPages = math.ceil(frameCount / (cols * rows))
	if #rawPages ~= expectedPages then
		return nil, string.format("pilot cutscene page count %d != %d", #rawPages, expectedPages)
	end
	local pages: any = {}
	for _, page in ipairs(rawPages) do
		if not isSafeRel(page) then
			return nil, "pilot cutscene page path invalid"
		end
		table.insert(pages, page)
	end
	local audio = rawget(raw, "audio")
	if not isSafeRel(audio) then
		return nil, "pilot cutscene audio path invalid"
	end
	return {
		fps = fps,
		durationMs = durationMs,
		frameCount = frameCount,
		cols = cols,
		rows = rows,
		frameSize = { fw, fh },
		pages = pages,
		pagesTotal = #pages,
		audio = audio,
	}, nil
end

-- Game Guardians keeps its 3D StageMaps room map (GuardianStage ->
-- GuardianRed). The pilot folder only supplies the pre-song cutscene pages
-- and dialogue audio, which play before the engine Start listener.
local function resolvePilotForPlay(manifest: any, song: any, diffEntry: any, basePath: string): any
	if not pilotSongMatch(manifest, song, diffEntry) then
		return nil
	end
	local rootPath = siblingPilotPath(basePath)
	local report: any = { active = false, manifestOk = false, rootPath = rootPath }
	local info: any = { rootPath = rootPath, report = report, valid = false }
	local cutscenePath = joinPath(rootPath, "cutscene/cutscene.json")
	local okCutRead, cutText = readWorkspaceText(cutscenePath)
	if not okCutRead then
		report.err = "pilot cutscene manifest read failed (" .. cutscenePath .. "): " .. tostring(cutText)
		return info
	end
	local okCutDecode, cutDecoded = decodeJson(cutText)
	if not okCutDecode then
		report.err = "pilot cutscene manifest JSON decode failed: " .. tostring(cutDecoded)
		return info
	end
	local cutscene, cutErr = normalizePilotCutscene(cutDecoded)
	if cutscene == nil then
		report.err = tostring(cutErr)
		return info
	end
	info.cutscene = cutscene
	info.valid = true
	report.manifestOk = true
	report.pagesTotal = cutscene.pagesTotal
	report.fps = cutscene.fps
	report.durationMs = cutscene.durationMs
	report.frameCount = cutscene.frameCount
	report.preloadedPages = 0
	report.introActive = false
	report.introSkipped = false
	report.introEnded = false
	return info
end

-- Converted MP4 cues in the pack run as a pre-song cutscene before the engine
-- Start listener, using the same page/audio player as the Game Guardians pilot.
local function resolvePreRollCutscene(stageInfo: any, basePath: string): any
	local cue = type(stageInfo) == "table" and stageInfo.preRollCue or nil
	local cutsceneRel = type(cue) == "table" and cue.cutscene or nil
	if not isSafeRel(cutsceneRel) then
		return nil
	end
	local report: any = {
		active = false,
		manifestOk = false,
		rootPath = basePath,
		cutsceneManifest = cutsceneRel,
	}
	local postRoll = tonumber(cue.postRoll) or 0
	if postRoll ~= postRoll or math.abs(postRoll) == math.huge then postRoll = 0 end
	local info: any = { rootPath = basePath, report = report, valid = false, preRollCue = cue,
		postRollMs = math.clamp(postRoll, 0, 30000) }
	report.postRollMs = info.postRollMs
	local cutscenePath = joinPath(basePath, cutsceneRel)
	local okCutRead, cutText = readWorkspaceText(cutscenePath)
	if not okCutRead then
		report.err = "pre-roll cutscene manifest read failed (" .. cutscenePath .. "): " .. tostring(cutText)
		return info
	end
	local okCutDecode, cutDecoded = decodeJson(cutText)
	if not okCutDecode then
		report.err = "pre-roll cutscene manifest JSON decode failed: " .. tostring(cutDecoded)
		return info
	end
	local cutscene, cutErr = normalizePilotCutscene(cutDecoded)
	if cutscene == nil then
		report.err = tostring(cutErr)
		return info
	end
	info.cutscene = cutscene
	info.valid = true
	report.manifestOk = true
	report.pagesTotal = cutscene.pagesTotal
	report.fps = cutscene.fps
	report.durationMs = cutscene.durationMs
	report.frameCount = cutscene.frameCount
	report.preloadedPages = 0
	report.introActive = false
	report.introSkipped = false
	report.introEnded = false
	return info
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
		preRollCue = scene ~= nil and scene.preRollCue or nil,
		callbacks = type(rawget(diffEntry, "scene")) == "table" and rawget(diffEntry.scene, "callbacks") or nil,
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
	local path = joinPath(stageMapsPath, mapName .. ".rbxmx")
	local cached = stageTemplateCache[path]
	if cached ~= nil then
		return cached
	end
	local okRead, text = readWorkspaceText(path)
	if not okRead or #text > 8000000 or string.sub(text, 1, 7) ~= "<roblox" then
		return nil
	end
	if type(getcustomassetFn) ~= "function" then
		return nil
	end
	local okAsset, model = atAssetIdentity(function()
		local okUri, uri = pcall(getcustomassetFn, path)
		if not okUri or type(uri) ~= "string" or uri == "" then
			return nil
		end
		local loaded = tryLoadObjects(function(u: any)
			return game:GetObjects(u)
		end, uri)
		if loaded == nil then
			loaded = tryLoadObjects(getobjectsFn, uri)
		end
		if loaded == nil then
			loaded = tryLoadObjects(getobjectsFn, path)
		end
		return loaded
	end)
	if not okAsset or model == nil or not model:IsA("Model") then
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
		for _, template in pairs(stageTemplateCache) do template:Destroy() end
		table.clear(stageTemplateCache)
	end
	stageTemplateCache[path] = model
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

local function preloadPlayIcons(ctx: any, song: any, diffEntry: any): number
	local rels: { string } = {}
	local seen: any = {}
	local function add(rel: any)
		if type(rel) == "string" and rel ~= "" and not seen[rel] then
			seen[rel] = true
			table.insert(rels, rel)
		end
	end
	add(songIconRel(song, diffEntry))
	add(type(song) == "table" and rawget(song, "iconPath") or nil)
	add(type(diffEntry) == "table" and rawget(diffEntry, "iconPath") or nil)
	local pickup = ctx.noteVisuals and ctx.noteVisuals.rules.CustardNote
	if pickup then add(pickup.headImage) end
	local swaps = type(diffEntry) == "table" and rawget(diffEntry, "swapIcons") or nil
	if type(swaps) == "table" then
		for _, entry in ipairs(swaps) do
			if type(entry) == "table" then
				add(rawget(entry, "iconPath"))
			end
		end
	end
	local localPlayer = game:GetService("Players").LocalPlayer
	local playerGui = localPlayer ~= nil and localPlayer:FindFirstChild("PlayerGui") or nil
	if #rels == 0 or playerGui == nil then
		if pickup then ctx.rep.noteVisualError = "Custard head preload needs PlayerGui." end
		ctx.rep.iconPreload = { total = #rels, loaded = 0 }
		return 0
	end
	local old = playerGui:FindFirstChild("__PFNIconPreload")
	if old ~= nil then
		old:Destroy()
	end
	local gui = Instance.new("ScreenGui")
	gui.Name = "__PFNIconPreload"
	gui.ResetOnSpawn = false
	gui.DisplayOrder = -10
	gui.Parent = playerGui
	local frame = Instance.new("Frame")
	frame.BackgroundTransparency = 1
	frame.BorderSizePixel = 0
	frame.Size = UDim2.fromOffset(3, 3)
	frame.Position = UDim2.fromScale(0.5, 0.5)
	frame.Parent = gui
	local samples: { any } = {}
	local pickupSample = nil
	for _, rel in ipairs(rels) do
		local content = loadLocalContent(ctx.basePath, rel)
		if content ~= nil then
			local image = Instance.new("ImageLabel")
			image.BackgroundTransparency = 1
			image.ImageContent = content
			image.ImageTransparency = 0.98
			image.Size = UDim2.fromOffset(3, 3)
			image.Parent = frame
			table.insert(samples, image)
			if pickup and rel == pickup.headImage then pickupSample = image end
		end
	end
	local contentProvider = game:GetService("ContentProvider")
	if contentProvider ~= nil and #samples > 0 then
		pcall(function()
			contentProvider:PreloadAsync(samples)
		end)
	end
	local deadline = os.clock() + 3
	repeat
		local missing = 0
		for _, image in ipairs(samples) do
			if image.Parent ~= nil and not image.IsLoaded then
				missing += 1
			end
		end
		if missing == 0 or not ctx.alive or os.clock() >= deadline then
			break
		end
		task.wait(0.03)
	until false
	local loaded = 0
	for _, image in ipairs(samples) do
		if image.IsLoaded then
			loaded += 1
		end
	end
	if pickup and ctx.noteVisuals and ctx.alive then
		if pickupSample and pickupSample.IsLoaded then
			ctx.noteVisuals.content = pickupSample.ImageContent
		else
			ctx.rep.noteVisualError = "Custard head did not load. Using the native head."
		end
	end
	gui:Destroy()
	ctx.rep.iconPreload = { total = #rels, ready = #samples, loaded = loaded }
	return loaded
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
		and (ctx.phase == "playing" or ctx.avatarPreparing == true)
		and state.inSong == true
		and globals.inSong ~= false
		and globals.getStage() == ctx.soloStage
end

local function charactersHidden(ctx: any): boolean
	local settings = ctx.refs.globals.Settings
	return ctx.spriteOnly == true
		or (settings ~= nil and settings.HideCharacters == true)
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

local function waitForSoloAvatars(ctx: any, timeoutSec: number): any
	local started = os.clock()
	local lastRefresh = -1
	local pending = 0
	local statuses: { string } = {}
	repeat
		if ctx.refreshSolo ~= nil and (lastRefresh < 0 or os.clock() - lastRefresh >= 0.05) then
			local ok, err = pcall(ctx.refreshSolo)
			if not ok then
				ctx.rep.presentationError = tostring(err)
				break
			end
			lastRefresh = os.clock()
		end
		pending = 0
		table.clear(statuses)
		for role, result in pairs(ctx.rep.avatars or {}) do
			if type(result) == "table" then
				local status = tostring(result.status or "loading")
				table.insert(statuses, tostring(role) .. "=" .. status)
				if
					status == "loading"
					or status == "fetching"
					or status == "applying"
					or status == "waiting-for-rig"
					or (role == "opponent" and status == "missing")
				then
					pending += 1
				end
			end
		end
		if pending == 0 or not ctx.alive or ctx.phase == "cleaning" or os.clock() - started >= timeoutSec then
			break
		end
		task.wait(0.05)
	until false
	table.sort(statuses)
	local assets: { any } = {}
	local rigs: { any } = {}
	local function addRig(rig: any)
		if rig == nil or rigs[rig] then
			return
		end
		rigs[rig] = true
		for _, asset in ipairs(rig:GetDescendants()) do
			table.insert(assets, asset)
		end
	end
	if not charactersHidden(ctx) then
		for _, job in pairs(ctx.soloRigs or {}) do
			addRig(job.rig)
		end
		local actor = ctx.refs.globals.currentCharacter
		if actor ~= nil then
			addRig(actor:GetActiveCharacter())
		end
	end
	local failed = 0
	local okPreload, preloadError = true, nil
	if #assets > 0 then
		okPreload, preloadError = pcall(function()
			game:GetService("ContentProvider"):PreloadAsync(assets, function(_, status)
				if status ~= Enum.AssetFetchStatus.Success then
					failed += 1
				end
			end)
		end)
	end
	return {
		waitedMs = math.floor((os.clock() - started) * 1000),
		pending = pending,
		statuses = statuses,
		assets = #assets,
		failed = failed,
		preloaded = okPreload,
		error = if okPreload then nil else tostring(preloadError),
	}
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
				local name = tostring(rawget(ev, "name") or "")
				local time = rawget(ev, "time")
				if name == "PFN HUD Alpha" and (type(time) ~= "number" or time ~= time) then
					time = -1 -- Preserve invalid input for the pre-start cue check.
				end
				table.insert(items, {
					time = tonumber(time) or 0,
					seq = seq,
					kind = "event",
					name = name,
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
	local sp = rawget(refs.globals, "songPlayer")
	if type(sp) == "table" then
		local v = rawget(sp, "timePosition")
		if type(v) == "number" and v == v and math.abs(v) < math.huge then
			if rawget(sp, "paused") == false or v > 0 then ctx.clockStarted = true end
			if ctx.clockStarted then
				local offset = type(conductor) == "table" and rawget(conductor, "Offset") or 0
				if type(offset) ~= "number" or offset ~= offset or math.abs(offset) == math.huge then offset = 0 end
				return (v + offset) * 1000
			end
		end
	end
	if type(conductor) == "table" then
		local v = rawget(conductor, "SongPosition")
		if type(v) == "number" and v == v and math.abs(v) < math.huge then
			return v
		end
	end
	if type(sp) == "table" then
		local v = rawget(sp, "timePosition")
		if type(v) == "number" and v == v and math.abs(v) < math.huge then
			return v * 1000
		end
	end
	local gte = rawget(refs.globals, "getTimeElapsed")
	if type(gte) == "function" then
		local ok, v = pcall(gte)
		if ok and type(v) == "number" and v == v and math.abs(v) < math.huge then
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
	local ok = atGameIdentity(function()
		if string.sub(mappedName, 1, 9) == "Codename " then
			return trigger(mappedName, params)
		end
		return trigger(mappedName, params[1], params[2])
	end)
	return ok
end

local STAGE_GLOW_COLORS = {
	Color3.fromRGB(49, 162, 253), Color3.fromRGB(49, 253, 140), Color3.fromRGB(247, 148, 247),
	Color3.fromRGB(249, 109, 99), Color3.fromRGB(251, 166, 51),
}

local function clearStageGlowObjects(ctx: any)
	if ctx.stageGlowTween ~= nil then ctx.stageGlowTween:Cancel() end
	if ctx.stageGlowBackgroundTween ~= nil then ctx.stageGlowBackgroundTween:Cancel() end
	if ctx.stageGlowEffect ~= nil then ctx.stageGlowEffect:Destroy() end
	for _, highlight in ipairs(ctx.stageGlowHighlights or {}) do highlight:Destroy() end
	for _, saved in ipairs(ctx.stageGlowSavedHighlights or {}) do
		if saved.obj.Parent ~= nil then saved.obj.Enabled = saved.enabled end
	end
	ctx.stageGlowEffect, ctx.stageGlowTween, ctx.stageGlowBackgroundTween = nil, nil, nil
	ctx.stageGlowHighlights, ctx.stageGlowSavedHighlights, ctx.stageGlowBackground = nil, nil, nil
end

local function applyStageGlow(ctx: any, value: any)
	local id = tonumber(value) or 0
	local enabled = id > 0 and id < math.huge
	local report = ctx.rep.stageGlow
	report.events += 1
	report.active = enabled
	local wasActive = ctx.stageGlowActive == true
	ctx.stageGlowToken = (ctx.stageGlowToken or 0) + 1
	if ctx.stageGlowTween ~= nil then
		ctx.stageGlowTween:Cancel()
		ctx.stageGlowTween = nil
	end
	if ctx.stageGlowBackgroundTween ~= nil and not (enabled and wasActive) then
		ctx.stageGlowBackgroundTween:Cancel()
		ctx.stageGlowBackgroundTween = nil
	end
	local effect = ctx.stageGlowEffect
	ctx.stageGlowActive = enabled
	if effect == nil and enabled then
		effect = Instance.new("ColorCorrectionEffect")
		effect.Name = "PFNStageGlow"
		effect.Enabled = true
		effect.Parent = game:GetService("Lighting")
		ctx.stageGlowEffect = effect
		ctx.stageGlowHighlights, ctx.stageGlowSavedHighlights = {}, {}
		local background = Instance.new("Highlight")
		table.insert(ctx.stageGlowHighlights, background)
		background.Name = "PFNStageGlowBackground"
		background.FillColor, background.OutlineColor = Color3.new(0, 0, 0), Color3.new(0, 0, 0)
		background.FillTransparency, background.OutlineTransparency = 1, 0
		background.DepthMode = Enum.HighlightDepthMode.Occluded
		background.Adornee = ctx.stageModel or ctx.soloStage
		background.Parent = ctx.stageFolder or ctx.soloStage
		ctx.stageGlowBackground = background
		local getCharacters = rawget(ctx.refs.globals, "getCharacters")
		local characters = if type(getCharacters) == "function" then getCharacters() else {}
		for _, side in pairs(characters) do
			for _, actor in pairs(side) do
				local char = actor.char
				for _, existing in ipairs(char:GetDescendants()) do
					if existing:IsA("Highlight") then
						table.insert(ctx.stageGlowSavedHighlights, {obj = existing, enabled = existing.Enabled})
						existing.Enabled = false
					end
				end
				local highlight = Instance.new("Highlight")
				table.insert(ctx.stageGlowHighlights, highlight)
				highlight.Name = "PFNStageGlowAvatar"
				highlight.FillColor, highlight.OutlineColor = Color3.new(0, 0, 0), Color3.new(0, 0, 0)
				highlight.FillTransparency, highlight.OutlineTransparency = 1, 0.999
				highlight.DepthMode = Enum.HighlightDepthMode.AlwaysOnTop
				highlight.Parent = char
			end
		end
		report.highlights = #ctx.stageGlowHighlights
	end
	if effect == nil then return end
	local color = if enabled then STAGE_GLOW_COLORS[id] or STAGE_GLOW_COLORS[math.random(1, #STAGE_GLOW_COLORS)]
		else Color3.new(1, 1, 1)
	report.color = {color.R, color.G, color.B}
	if enabled and wasActive then
		effect.TintColor = color
		return
	end
	local duration = 1 / ctx.rate
	ctx.stageGlowTween = game:GetService("TweenService"):Create(effect, TweenInfo.new(duration), {TintColor = color})
	ctx.stageGlowTween:Play()
	ctx.stageGlowBackgroundTween = game:GetService("TweenService"):Create(ctx.stageGlowBackground,
		TweenInfo.new(duration), {FillTransparency = if enabled then 0 else 1})
	ctx.stageGlowBackgroundTween:Play()
	if not enabled then
		local token = ctx.stageGlowToken
		task.delay(duration, function()
			if ctx.stageGlowToken == token and ctx.stageGlowEffect == effect then
				clearStageGlowObjects(ctx)
			end
		end)
	end
end

local function installStageGlow(ctx: any): boolean
	local manager = rawget(ctx.refs.globals, "EventManager")
	local cases = type(manager) == "table" and rawget(manager, "eventCases") or nil
	if type(cases) ~= "table" or type(rawget(cases, "Blammed Lights")) ~= "function" then return false end
	ctx.stageGlowCases = cases
	ctx.stageGlowPrevious = rawget(cases, "Blammed Lights")
	ctx.rep.stageGlow = {installed = true, active = false, events = 0}
	ctx.stageGlowWrapper = function(value: any)
		if ctx.alive and activeCtx == ctx then applyStageGlow(ctx, value) end
	end
	-- The native handler retains its active flag after destroying its effect on clearUp.
	rawset(cases, "Blammed Lights", ctx.stageGlowWrapper)
	return true
end

local function restoreStageGlow(ctx: any)
	if ctx.stageGlowCases ~= nil and rawget(ctx.stageGlowCases, "Blammed Lights") == ctx.stageGlowWrapper then
		rawset(ctx.stageGlowCases, "Blammed Lights", ctx.stageGlowPrevious)
	end
	ctx.stageGlowCases, ctx.stageGlowWrapper, ctx.stageGlowPrevious = nil, nil, nil
	ctx.stageGlowToken = (ctx.stageGlowToken or 0) + 1
	clearStageGlowObjects(ctx)
	ctx.stageGlowActive = false
	if ctx.rep.stageGlow ~= nil then ctx.rep.stageGlow.active = false end
end

local function installCameraZoomCompletion(ctx: any): boolean
	local globals = ctx.refs.globals
	local manager = rawget(globals, "EventManager")
	local cases = type(manager) == "table" and rawget(manager, "eventCases") or nil
	local previous = type(cases) == "table" and rawget(cases, "Codename Camera Zoom") or nil
	if type(previous) ~= "function" then return false end
	ctx.zoomCompletionCases, ctx.zoomCompletionPrevious = cases, previous
	ctx.zoomCompletionTokens, ctx.zoomCompletionConnections = {}, {}
	ctx.zoomCompletionWrapper = function(list: any, ...: any)
		local cameraName = type(list) == "table" and (if list[3] == "camHUD" then "camHUD" else "camGame") or nil
		if cameraName == nil then return previous(list, ...) end
		local token = (ctx.zoomCompletionTokens[cameraName] or 0) + 1
		ctx.zoomCompletionTokens[cameraName] = token
		local final = tonumber(list[9])
		if final == nil or final ~= final or final <= 0 or final == math.huge or list[1] ~= true then
			return previous(list, ...)
		end
		local camera = globals.getCamera(cameraName)
		local originalTween = globals.tweenProperty
		local wrappedTween = function(property: any, target: any, duration: any, easing: any, completed: any)
			local tween = originalTween(property, target, duration, easing, completed)
			if property == cameraName .. ".defaultZoom" and tween ~= nil then
				local connection = tween.Completed:Connect(function()
					if ctx.alive and activeCtx == ctx and ctx.zoomCompletionTokens ~= nil
						and ctx.zoomCompletionTokens[cameraName] == token
						and globals.getCamera(cameraName) == camera then camera.defaultZoom = final end
				end)
				table.insert(ctx.zoomCompletionConnections, connection)
			end
			return tween
		end
		-- The source resets default zoom after the final tween write, not at a scheduled timestamp.
		globals.tweenProperty = wrappedTween
		local ok, result = pcall(previous, list, ...)
		if globals.tweenProperty == wrappedTween then globals.tweenProperty = originalTween end
		if not ok then error(result) end
		return result
	end
	rawset(cases, "Codename Camera Zoom", ctx.zoomCompletionWrapper)
	return true
end

local function restoreCameraZoomCompletion(ctx: any)
	if ctx.zoomCompletionCases ~= nil and rawget(ctx.zoomCompletionCases, "Codename Camera Zoom") == ctx.zoomCompletionWrapper then
		rawset(ctx.zoomCompletionCases, "Codename Camera Zoom", ctx.zoomCompletionPrevious)
	end
	for _, connection in ipairs(ctx.zoomCompletionConnections or {}) do connection:Disconnect() end
	ctx.zoomCompletionCases, ctx.zoomCompletionPrevious, ctx.zoomCompletionWrapper = nil, nil, nil
	ctx.zoomCompletionConnections, ctx.zoomCompletionTokens = nil, nil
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
	gui.IgnoreGuiInset = true
	gui.DisplayOrder = 90
	gui.Parent = localPlayer.PlayerGui
	ctx.overlayGui = gui
	return gui
end

local function bindCanvas(ctx: any, root: any)
	local scale = root:FindFirstChildOfClass("UIScale") or Instance.new("UIScale")
	scale.Parent = root
	local function resize()
		local parent = root.Parent
		if parent ~= nil then
			local size = parent.AbsoluteSize
			scale.Scale = math.max(0.01, math.min(size.X / 1280, size.Y / 720))
		end
	end
	resize()
	ctx.layoutConnections = ctx.layoutConnections or {}
	if root.Parent ~= nil then
		table.insert(ctx.layoutConnections, root.Parent:GetPropertyChangedSignal("AbsoluteSize"):Connect(resize))
	end
end

local function getEventCanvas(ctx: any): any
	if ctx.eventCanvas ~= nil and ctx.eventCanvas.Parent ~= nil then
		return ctx.eventCanvas
	end
	local gui = getEventOverlay(ctx)
	if gui == nil then return nil end
	local root = Instance.new("Frame")
	root.Name = "EventCanvas"
	root.BackgroundTransparency = 1
	root.AnchorPoint = Vector2.new(0.5, 0.5)
	root.Position = UDim2.fromScale(0.5, 0.5)
	root.Size = UDim2.fromOffset(1280, 720)
	root.Parent = gui
	bindCanvas(ctx, root)
	ctx.eventCanvas = root
	return root
end

local DAY_ROOMS = {OpenField = true, CloudDoors = true, HighSchool = true, Shore = true, Izzyday = true,
	WhiteGallery = true, Kora = true, Mustard = true, LivingRoom = true, PizzaTime = true, Yuh = true}
local LIGHTING_PROPERTIES = {"ClockTime", "Brightness", "Ambient", "OutdoorAmbient", "ExposureCompensation",
	"EnvironmentDiffuseScale", "EnvironmentSpecularScale", "ColorShift_Top", "ColorShift_Bottom", "FogStart", "FogEnd",
	"FogColor", "GlobalShadows"}

local StageScenery = {}
StageScenery.colors = {Color3.fromHex("00F7FF"), Color3.fromHex("00FF22"), Color3.fromHex("FF00F7"),
	Color3.fromHex("FF1313"), Color3.fromHex("FBFF00")}

function StageScenery.beat(ctx: any, ms: number): number
	local start, beat, bpm = 0, 0, ctx.bpm or 100
	for _, change in ipairs(ctx.stageTempo or {}) do
		if change.startTime > ms then break end
		beat += (change.startTime - start) * bpm / 60000
		start, bpm = change.startTime, change.bpm
	end
	return beat + (ms - start) * bpm / 60000
end

function StageScenery.prepare(ctx: any, decoded: any)
	ctx.stageTempo = rawget(decoded, "bpmChanges") or {}
	ctx.stagePulses, ctx.stageLights, ctx.stageKilns = {}, {}, {{t = 0, value = 0, beat = 0}}
	for _, group in ipairs(decoded.song.events or {}) do
		for _, event in ipairs(group[2] or {}) do
			if event[1] == "Add Camera Zoom" then
				table.insert(ctx.stagePulses, {t = group[1]})
			elseif event[1] == "Blammed Lights" then
				table.insert(ctx.stageLights, {t = group[1], value = tonumber(event[2]) or 0})
			end
		end
	end
	local callbacks = ctx.stageSceneInfo and ctx.stageSceneInfo.callbacks
	if callbacks and callbacks.kind == "firebrand"
		and callbacks.sourceSha256 == "801d1675de4e616bd5296b8765798bb98395177f7e1f57a99517af6080b64c5b" then
		for _, event in ipairs(decoded.pfnEvents or {}) do
			local params = event.params or {}
			local mode = tonumber(params[2])
			if (event.name == "PFN Stage Call" or event.name == "HScript Call") and #params == 2
				and params[1] == "beatSwitch" and type(params[2]) == "string"
				and table.find({"0", "1", "2", "3", "4"}, params[2]) ~= nil then
				table.insert(ctx.stageKilns, {t = event.time, value = mode,
					beat = math.floor(StageScenery.beat(ctx, event.time))})
			end
		end
	end
	for _, list in ipairs({ctx.stagePulses, ctx.stageLights, ctx.stageKilns}) do
		table.sort(list, function(a: any, b: any) return a.t < b.t end)
	end
end

function StageScenery.at(list: any, ms: number): any
	local lo, hi = 0, #list
	while lo < hi do
		local mid = math.ceil((lo + hi) / 2)
		if list[mid].t <= ms then lo = mid else hi = mid - 1 end
	end
	return list[lo]
end

function StageScenery.transition(opening: string, changes: any, i: number): any
	local change = changes[i]
	local before = if i == 1 then change.t else change.t - changes[i - 1].t
	local after = if i == #changes then math.huge else changes[i + 1].t - change.t
	local duration = 0
	if math.min(before, after) >= 260 and change.map ~= "DeadLight" then
		if string.match(change.map, "^Forest") then duration = 420
		elseif string.match(change.map, "^Fracture") then duration = 115
		elseif change.map ~= "LostSignal" then duration = 210 end
	end
	return {t = change.t, duration = math.min(duration, after * 0.45),
		previous = if i == 1 then opening else changes[i - 1].map}
end

function StageScenery.softenBackdrop(room: Model)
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

function StageScenery.mount(room: any, sourcePivot: any, scale: number): any
	if room:GetAttribute("ProfileVersion") ~= 3 then return nil end
	local props = room:FindFirstChild("Scenery")
	if props == nil then return nil end
	local look = {room = room, frame = room:GetPivot(), scale = scale, emitters = {}, moving = {}, kilns = {},
		lastStep = -1, lastColor = -1}
	for _, part in ipairs(props:GetDescendants()) do
		if not part:IsA("BasePart") or part.Transparency >= 1 then continue end
		local label, name = part.Name, room.Name
		local kiln = if name == "Firebrand" then tonumber(string.match(label, "^BeatLight(%d+)$")) else nil
		if kiln and kiln >= 1 and kiln <= 8 then
			look.kilns[kiln] = {part = part, lamp = part:FindFirstChildWhichIsA("PointLight")}
		elseif (name == "OpenField" and (label == "LanternGlass" or label == "LampPool"))
			or (name == "CloudDoors" and (label == "PortalEdge" or label == "ThresholdLight" or label == "DoorSpill"))
			or (name == "Philly" and label == "Window") then
			local lamp = part:FindFirstChildWhichIsA("PointLight")
			table.insert(look.emitters, {part = part, base = part.Color, alpha = part.Transparency,
				lamp = lamp, level = if lamp then lamp.Brightness else 0})
		end
		local pivot = part:GetAttribute(if name == "Ena" then "FloatPivot" else "BurstPivot")
		local delta = part:GetAttribute("BurstVector")
		local phase = part:GetAttribute("Phase")
		if (name == "Ena" or string.match(name, "^Fracture")) and typeof(pivot) == "Vector3"
			and (name == "Ena" or typeof(delta) == "Vector3") then
			table.insert(look.moving, {part = part, home = look.frame:ToObjectSpace(part.CFrame),
				pivot = sourcePivot:PointToObjectSpace(pivot) * scale, delta = delta or Vector3.zero})
		elseif name == "GuardianRed" and label == "Rift" and type(phase) == "number" then
			table.insert(look.moving, {part = part, home = look.frame:ToObjectSpace(part.CFrame), phase = phase})
		end
	end
	return look
end

function StageScenery.draw(ctx: any, ms: number)
	local look = ctx.stageScenery
	if look == nil or ctx.cuesHidden then return end
	local reduced = ctx.reducedMotion == true or game:GetService("GuiService").ReducedMotionEnabled
	local beat = StageScenery.beat(ctx, ms)
	local cue = StageScenery.at(ctx.stagePulses or {}, ms)
	local pulse = if reduced or cue == nil then 0 else math.exp((cue.t - ms) / 160)
	local lightCue = StageScenery.at(ctx.stageLights or {}, ms)
	local light = if lightCue then lightCue.value else nil
	local name = look.room.Name
	local step, color = 0, 0
	if name == "Philly" then
		color = if reduced then 1 else (math.floor(math.max(beat, 0) / 4) * 3) % #StageScenery.colors + 1
		step = if reduced then 18 elseif ms <= 0 then 0 else math.round(24 * (1 - 0.85 * ((beat / 4) % 1) ^ 3))
	elseif name == "OpenField" then
		color = if light and light > 0 then (light - 1) % #StageScenery.colors + 1 else 0
		step = if color == 0 then 0 else math.round(12 + 12 * pulse)
	elseif name == "CloudDoors" then
		step = if light == 0 then 0 else math.round(8 + 16 * pulse)
	end
	if step ~= look.lastStep or color ~= look.lastColor then
		look.lastStep, look.lastColor = step, color
		local amount = step / 24
		for _, emitter in ipairs(look.emitters) do
			local part = emitter.part
			if name == "Philly" then
				part.Color, part.Transparency = StageScenery.colors[color], 1 - amount
			elseif name == "OpenField" then
				part.Color = if color == 0 then Color3.fromHex("9B784D")
					else StageScenery.colors[color]:Lerp(Color3.new(1, 1, 1), 0.26 * pulse)
				part.Transparency = if part.Name == "LampPool" then 1 - 0.48 * amount else 0.32 * (1 - amount)
			else
				part.Color = emitter.base:Lerp(Color3.new(1, 1, 1), 0.25 * pulse)
				part.Transparency = 1 - (1 - emitter.alpha) * amount
			end
			if emitter.lamp then
				emitter.lamp.Enabled, emitter.lamp.Brightness = amount > 0, emitter.level * amount * 2.15
				emitter.lamp.Color = part.Color
			end
		end
	end
	local pattern = StageScenery.at(ctx.stageKilns or {}, ms)
	if pattern then
		local mode, index = pattern.value, math.floor(beat) - pattern.beat
		for i, emitter in pairs(look.kilns) do
			local active = mode == 0 or (mode == 1 and index % 8 == i - 1)
				or (mode == 2 and (index + i - 1) % 2 == 0) or (mode == 3 and index % 2 == 0)
			local glow = if reduced then 0.53 elseif active then 0.2 + 0.8 * math.exp(-(beat % 1) * 4) else 0.06
			emitter.part.Transparency = 0.88 * (1 - glow)
			if emitter.lamp then emitter.lamp.Brightness, emitter.lamp.Enabled = glow * 1.35, glow > 0.08 end
		end
	end
	for _, motion in ipairs(look.moving) do
		if motion.phase then
			local phase = ms * 0.0048 - motion.phase
			local offset = if reduced then Vector3.zero else Vector3.new(0.35 * math.sin(phase), 0.21 * math.cos(phase * 2), 0)
			motion.part.CFrame = look.frame * CFrame.new(offset * look.scale) * motion.home
		else
			local phase = ms * 0.0005
			local delta = if reduced then Vector3.zero elseif name == "Ena"
				then Vector3.new(-0.37 * math.cos(phase), -0.33 * math.sin(phase), 0) else motion.delta * pulse
			local angle = if reduced then 0 elseif name == "Ena" then math.rad(0.5) * math.cos(phase * 2)
				else pulse * 0.118 * motion.delta.X
			motion.part.CFrame = look.frame * CFrame.new(motion.pivot + delta * look.scale)
				* CFrame.Angles(0, 0, angle) * CFrame.new(-motion.pivot) * motion.home
		end
	end
	if ctx.rep.stageScenery then
		ctx.rep.stageScenery.reducedMotion = reduced
		ctx.rep.stageScenery.light = light
		ctx.rep.stageScenery.kilnMode = if pattern then pattern.value else nil
	end
end

function StageScenery.lighting(ctx: any, ms: number)
	local transition = ctx.stageLightingTransition
	if transition == nil then return end
	local reduced = ctx.reducedMotion == true or game:GetService("GuiService").ReducedMotionEnabled
	local t = if reduced or transition.duration <= 0 then 1 else math.clamp((ms - transition.t) / transition.duration, 0, 1)
	local mix = t * t * (3 - 2 * t)
	local lighting = game:GetService("Lighting")
	for _, key in ipairs(LIGHTING_PROPERTIES) do
		local a, b = transition.from[key], transition.target[key]
		if typeof(a) == "Color3" and typeof(b) == "Color3" then lighting[key] = a:Lerp(b, mix)
		elseif type(a) == "number" and type(b) == "number" then
			lighting[key] = if key == "ClockTime" then (a + ((b - a + 12) % 24 - 12) * mix) % 24 else a + (b - a) * mix
		end
	end
	for _, key in ipairs({"TintColor", "Saturation", "Contrast"}) do
		local a, b = transition.from[key], transition.target[key]
		if typeof(a) == "Color3" and typeof(b) == "Color3" then ctx.stageGrade[key] = a:Lerp(b, mix)
		elseif type(a) == "number" and type(b) == "number" then ctx.stageGrade[key] = a + (b - a) * mix end
	end
	if t >= 1 then ctx.stageLightingTransition = nil end
end

local function setStageLighting(ctx: any, mapName: string, change: any?)
	local lighting = game:GetService("Lighting")
	if ctx.savedLighting == nil then
		ctx.savedLighting = {}
		ctx.savedLightingEffects = {}
		ctx.savedAtmospheres = {}
		for _, key in ipairs(LIGHTING_PROPERTIES) do ctx.savedLighting[key] = lighting[key] end
		for _, effect in ipairs(lighting:GetChildren()) do
			if effect:IsA("PostEffect") then
				table.insert(ctx.savedLightingEffects, {obj = effect, enabled = effect.Enabled})
				effect.Enabled = false
			elseif effect:IsA("Atmosphere") then
				table.insert(ctx.savedAtmospheres, {obj = effect, density = effect.Density, haze = effect.Haze, glare = effect.Glare})
				effect.Density, effect.Haze, effect.Glare = 0, 0, 0
			end
		end
	end
	ctx.stageLightingTransition = nil
	local profile = if ctx.stageModel then ctx.stageModel:GetAttributes() else {}
	if profile.ProfileVersion == 3 then
		for _, key in ipairs(LIGHTING_PROPERTIES) do
			if profile[key] ~= nil then lighting[key] = profile[key] end
		end
		lighting.ColorShift_Top, lighting.ColorShift_Bottom = Color3.new(0, 0, 0), Color3.new(0, 0, 0)
		if ctx.stageGrade == nil then
			ctx.stageGrade = Instance.new("ColorCorrectionEffect")
			ctx.stageGrade.Name = "PFNStageGrade"
			ctx.stageGrade.Parent = lighting
		end
		for _, key in ipairs({"TintColor", "Saturation", "Contrast"}) do ctx.stageGrade[key] = profile[key] end
		if change and change.duration > 0 then
			local previous = loadStageTemplate(change.previous, ctx.stageSceneInfo.stageMapsPath)
			if previous and previous:GetAttribute("ProfileVersion") == 3 then
				ctx.stageLightingTransition = {t = change.t, duration = change.duration,
					from = previous:GetAttributes(), target = profile}
			end
		end
		ctx.rep.lighting = {mode = "profile", map = mapName, palette = profile.Grade, profileVersion = profile.ProfileVersion}
		return
	end
	if ctx.stageGrade then ctx.stageGrade:Destroy(); ctx.stageGrade = nil end
	local day = DAY_ROOMS[mapName] == true
	lighting.ClockTime = if day then 14 else 0
	lighting.Brightness = if day then 1.2 else 0
	lighting.Ambient = if day then Color3.fromRGB(125, 125, 125) else Color3.fromRGB(52, 52, 66)
	lighting.OutdoorAmbient = lighting.Ambient
	lighting.ExposureCompensation = 0
	lighting.EnvironmentDiffuseScale = 0
	lighting.EnvironmentSpecularScale = 0
	lighting.ColorShift_Top = Color3.new(0, 0, 0)
	lighting.ColorShift_Bottom = Color3.new(0, 0, 0)
	lighting.FogStart = 100000
	lighting.FogEnd = 100001
	ctx.rep.lighting = {mode = if day then "day" else "night", map = mapName}
end

local function restoreStageLighting(ctx: any)
	ctx.stageLightingTransition = nil
	if ctx.stageGrade then ctx.stageGrade:Destroy(); ctx.stageGrade = nil end
	if ctx.savedLighting ~= nil then
		local lighting = game:GetService("Lighting")
		for key, value in pairs(ctx.savedLighting) do lighting[key] = value end
		for _, record in ipairs(ctx.savedLightingEffects or {}) do
			if record.obj.Parent ~= nil then record.obj.Enabled = record.enabled end
		end
		for _, record in ipairs(ctx.savedAtmospheres or {}) do
			if record.obj.Parent ~= nil then
				record.obj.Density, record.obj.Haze, record.obj.Glare = record.density, record.haze, record.glare
			end
		end
		ctx.savedLighting = nil
		ctx.savedLightingEffects = nil
		ctx.savedAtmospheres = nil
	end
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
			if rec.mode == "sound" then rec.obj:Stop() else rec.obj.Visible = false end
			if rec.mode ~= "sound" and rec.obj:IsA("VideoFrame") and rec.obj.Playing then
				rec.obj:Pause()
			end
			if rec.audio ~= nil and rec.audio.Playing then
				rec.audio:Stop()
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
	StageScenery.softenBackdrop(clone)
	local authored = template:GetAttribute("SceneVersion") == 2
	for _, d in ipairs(clone:GetDescendants()) do
		if d:IsA("BasePart") then
			d.CanCollide = false
			d.CanQuery = false
			d.CanTouch = false
			if not authored then d.CastShadow = false end
			-- Generic no-art rooms ship pure-black scenery; lift it to a
			-- readable dark grey instead of a black slab.
			if not authored and d.Color == Color3.new(0, 0, 0) then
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
	if not authored and floor ~= nil and floor:IsA("BasePart") then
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
	return clone, nil, StageScenery.mount(clone, template:GetPivot(), clone:GetScale() / template:GetScale())
end

-- Swaps the active room for a later (or earlier, when seeking) map. The old
-- clone is only removed after the replacement is mounted.
local function switchStageMap(ctx: any, mapName: string, change: any?): boolean
	if ctx.stageModel == nil or ctx.stageMapName == mapName or ctx.cuesHidden then
		return false
	end
	local ok, clone, _, look = pcall(buildStageModel, ctx, mapName)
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
	ctx.stageScenery = look
	ctx.rep.stageScenery = if look then {map = mapName, emitters = #look.emitters, moving = #look.moving,
		kilns = #look.kilns} else nil
	if ctx.stageGlowBackground ~= nil then ctx.stageGlowBackground.Adornee = clone end
	setStageLighting(ctx, mapName, change)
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
	if ctx.stageModel ~= nil and type(info.changes) == "table" and #info.changes > 0 then
		local want = info.mapName
		local transition = nil
		for index, change in ipairs(info.changes) do
			if t >= change.t then
				want = change.map
				transition = StageScenery.transition(info.mapName, info.changes, index)
			end
		end
		if want ~= ctx.stageMapName then
			switchStageMap(ctx, want, transition)
		end
	end
	if (ctx.stageScenery ~= nil or ctx.stageLightingTransition ~= nil) and not ctx.stageSceneryFailed then
		local okLook, errLook = pcall(function()
			StageScenery.lighting(ctx, t)
			StageScenery.draw(ctx, t)
		end)
		if not okLook then
			ctx.stageSceneryFailed = true
			ctx.rep.stageSceneryError = tostring(errLook)
		end
	end
	local objs = ctx.stageCueObjects
	if objs == nil then
		return
	end
	local playing = ctx.phase == "playing" or ctx.phase == "finishing" or ctx.phase == "preparing"
	local visibleImages: { [string]: any } = {}
	for _, rec in ipairs(objs) do
		local cue = rec.cue
		local obj = rec.obj
		local start = if cue.preRoll then -(info.prerollMax or 0) + cue.t0 else cue.t0
		local stop = if cue.preRoll then -(info.prerollMax or 0) + cue.t1 else cue.t1
		local cueTime = t
		local active = playing and not ctx.cuesHidden and cueTime >= start and cueTime < stop
		if active and (cue.composition == "background" or cue.motion) then
			active = not (ctx.reducedMotion or game:GetService("GuiService").ReducedMotionEnabled)
		end
		if cue.ending ~= nil and ctx.ending ~= cue.ending then
			active = false
		end
		if cue.preRoll and ctx.skipPreRollCues then
			active = false
		end
		if rec.mode ~= "sound" then obj.Visible = active end
		if rec.mode == "sound" then
			local songPlayer = rawget(ctx.refs.globals, "songPlayer")
			local paused = type(songPlayer) == "table" and rawget(songPlayer, "paused") == true
			local position = math.max(0, (cueTime - start) / 1000 * cue.rate)
			obj.PlaybackSpeed = math.max(0.01, cue.rate * (ctx.rate or 1))
			if active and obj.IsLoaded and obj.TimeLength > 0 and (cue.loop or position < obj.TimeLength) then
				if cue.loop and obj.TimeLength > 0 then position %= obj.TimeLength end
				if paused then
					if obj.Playing then obj:Pause() end
				else
					if not rec.triggered or math.abs(obj.TimePosition - position) > 0.16 then
						obj.TimePosition = position
					end
					if not obj.Playing then obj:Play() end
				end
				rec.triggered = true
			else
				if obj.Playing or rec.triggered then obj:Stop() end
				rec.triggered = false
			end
		elseif rec.mode == "cutscene" then
			if active then
				local clip = rec.clip
				local origin = start + ((cue.playbackOrigin or cue.t0) - cue.t0)
				local elapsedMs = math.max(0, (cueTime - origin) * (cue.rate or 1))
				local opacity = cue.opacity or 1
				if cue.fadeIn and cue.fadeIn > 0 then
					opacity *= math.clamp((cueTime - start) / cue.fadeIn, 0, 1)
				end
				if cue.fadeOut and cue.fadeOut > 0 then
					opacity *= math.clamp((stop - cueTime) / cue.fadeOut, 0, 1)
				end
				if cue.loop and clip.durationMs > 0 then
					elapsedMs %= clip.durationMs
				elseif elapsedMs > clip.durationMs then
					elapsedMs = clip.durationMs
				end
				local frame = math.clamp(math.floor(elapsedMs * clip.fps / 1000), 0, clip.frameCount - 1)
				if frame ~= rec.frame then
					local cells = clip.cols * clip.rows
					local cell = frame % cells
					local pageIndex = frame // cells + 1
					local page = rec.pages[pageIndex]
					if page ~= nil then
						page.ImageRectOffset = Vector2.new(
							(cell % clip.cols) * clip.frameSize[1],
							(cell // clip.cols) * clip.frameSize[2]
						)
						local previous = rec.pages[rec.page]
						if previous and previous ~= page then previous.Visible = false end
						page.Visible = true
						rec.frame = frame
						rec.page = pageIndex
					end
				end
				local visiblePage = rec.pages[rec.page]
				if visiblePage ~= nil then visiblePage.ImageTransparency = 1 - opacity end
				local audio = rec.audio
				if audio ~= nil and audio.IsLoaded then
					audio.Volume = if cue.muted then 0 elseif cue.volume ~= nil then math.clamp(cue.volume, 0, 1)
						elseif cue.preRoll then 0.48 else 1
					audio.PlaybackSpeed = math.max(0.01, (ctx.rate or 1) * (cue.rate or 1))
					local targetSec = elapsedMs / 1000
					local songPlayer = rawget(ctx.refs.globals, "songPlayer")
					local paused = type(songPlayer) == "table" and rawget(songPlayer, "paused") == true
					if not paused and math.abs(audio.TimePosition - targetSec) > 0.16 then
						audio.TimePosition = targetSec
					end
					if paused and audio.Playing then
						audio:Pause()
					elseif not paused and not audio.Playing and (cue.loop or elapsedMs < clip.durationMs)
						and (not audio.TimeLength or audio.TimeLength <= 0 or targetSec < audio.TimeLength) then
						audio:Play()
					end
				end
			elseif rec.audio ~= nil and rec.audio.Playing then
				rec.audio:Stop()
			end
		elseif cue.kind == "video" then
			if active and not obj.IsLoaded and not rec.failedCounted and (cueTime - start) > 2000 then
				-- Raw local MP4s cannot load in the live client; count once.
				rec.failedCounted = true
				local sc = ctx.rep.stageScene
				if type(sc) == "table" and (sc.cuesFailed == nil or type(sc.cuesFailed) == "number") then
					sc.cuesFailed = (sc.cuesFailed or 0) + 1
				end
			end
			if active and obj.IsLoaded then
				local pos = (cueTime - start) / 1000 * cue.rate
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
		elseif active then
			local previous = visibleImages[cue.path]
			if previous ~= nil then previous.Visible = false end
			visibleImages[cue.path] = obj
			local elapsed = math.max(0, cueTime - start)
			local opacity = cue.opacity or 1
			if cue.fadeIn and cue.fadeIn > 0 then opacity *= math.min(1, elapsed / cue.fadeIn) end
			if cue.fadeOut and cue.fadeOut > 0 then opacity *= math.max(0, math.min(1, (stop - cueTime) / cue.fadeOut)) end
			if cue.sheet ~= nil then
				local w, h, cols, count = table.unpack(cue.sheet)
				local frame = math.max(0, math.floor(cue.frame or (elapsed * cue.fps / 1000)))
				frame = if cue.loop then frame % count else math.min(frame, count - 1)
				obj.ImageRectOffset = Vector2.new((frame % cols) * w, math.floor(frame / cols) * h)
			end
			if cue.titleCard then
				opacity *= math.min(math.clamp(elapsed / 1000, 0, 1), math.clamp((stop - cueTime) / 1000, 0, 1))
			end
			obj.ImageTransparency = 1 - opacity
		end
	end
end

local loadPilotAsset: any

local function stageFilmSurface(ctx: any): SurfaceGui?
	if ctx.filmPlane then return ctx.filmSurface end
	if not ctx.stageModel or not ctx.stageFolder then return nil end
	-- The room clones share an origin. Keep the screen through timed room swaps.
	local plane = Instance.new("Part")
	plane.Name = "StageFilm"
	plane.Anchored = true
	plane.CanCollide, plane.CanTouch, plane.CanQuery = false, false, false
	plane.Transparency, plane.CastShadow = 1, false
	local scale = ctx.stageModel:GetScale()
	plane.Size = Vector3.new(48 * scale, 27 * scale, 0.05)
	plane.CFrame = ctx.stageModel:GetPivot() * CFrame.new(0, 5 * scale, -9 * scale) * CFrame.Angles(0, math.pi, 0)
	local surface = Instance.new("SurfaceGui")
	surface.Name = "Background"
	surface.Face = Enum.NormalId.Front
	surface.SizingMode = Enum.SurfaceGuiSizingMode.FixedSize
	surface.CanvasSize = Vector2.new(1280, 720)
	surface.LightInfluence = 0
	surface.AlwaysOnTop = false
	surface.Parent = plane
	plane.Parent = ctx.stageFolder
	ctx.filmPlane, ctx.filmSurface = plane, surface
	return surface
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
	local warmup = Instance.new("Frame")
	warmup.Name = "CueWarmup"
	warmup.BackgroundTransparency = 1
	warmup.BorderSizePixel = 0
	warmup.AnchorPoint = Vector2.new(0.5, 0.5)
	warmup.Position = UDim2.fromScale(0.5, 0.5)
	warmup.Size = UDim2.fromOffset(3, 3)
	warmup.ZIndex = 0
	warmup.Parent = container
	local preload: { any } = {}
	local samples: { any } = {}
	local imageSamples: { any } = {}
	local soundSamples: { any } = {}
	local warmedImages: { any } = {}
	local function warmImage(image: any, parent: any)
		table.insert(warmedImages, {image = image, parent = parent, position = image.Position,
			size = image.Size, anchor = image.AnchorPoint, transparency = image.ImageTransparency})
		image.AnchorPoint = Vector2.zero
		image.Position = UDim2.fromScale(0, 0)
		image.Size = UDim2.fromScale(1, 1)
		image.ImageTransparency = 0.98
		image.Visible = true
		image.Parent = warmup
	end
	local failed = 0
	local cueErrors: { string } = {}
	local compositionLimits: { string } = {}
	local objs: { any } = {}
	for _, cue in ipairs(ctx.stageSceneInfo.cues) do
		if cue.preRoll and ctx.skipPreRollCues then continue end
		local ok, rec = pcall(function()
			if cue.kind == "sound" then
				local asset = loadPilotAsset(ctx.basePath, cue.path)
				if asset == nil then return {failed = true, reason = "sound asset unavailable"} end
				local sound = Instance.new("Sound")
				sound.Name = "EventSound"
				sound.SoundId = asset
				sound.Volume = cue.volume or 1
				sound.PlaybackSpeed = cue.rate * (ctx.rate or 1)
				sound.Looped = cue.loop
				sound.Parent = container
				table.insert(preload, sound)
				table.insert(soundSamples, sound)
				return {mode = "sound", obj = sound}
			end
			if cue.kind == "video" and type(cue.cutscene) == "string" and isSafeRel(cue.cutscene) then
				local okRead, cutText = readWorkspaceText(joinPath(ctx.basePath, cue.cutscene))
				if not okRead then
					return { failed = true, reason = "cutscene manifest read failed: " .. tostring(cutText) }
				end
				local okDecode, decoded = decodeJson(cutText)
				if not okDecode then
					return { failed = true, reason = "cutscene manifest decode failed: " .. tostring(decoded) }
				end
				local clip, clipErr = normalizePilotCutscene(decoded)
				if clip == nil then
					return { failed = true, reason = tostring(clipErr or "cutscene manifest invalid") }
				end
				local frameRoot = Instance.new("Frame")
				frameRoot.Name = "StageCueCutscene"
				frameRoot.BackgroundTransparency = 1
				frameRoot.BorderSizePixel = 0
				frameRoot.ZIndex = 2
				frameRoot.ClipsDescendants = true
				local rect = cue.rect
				if type(rect) == "table" then
					frameRoot.AnchorPoint = Vector2.new(0, 0)
					frameRoot.Position = UDim2.fromScale(rect[1], rect[2])
					frameRoot.Size = UDim2.fromScale(rect[3], rect[4])
				else
					frameRoot.AnchorPoint = Vector2.new(0.5, 0.5)
					frameRoot.Position = UDim2.fromScale(0.5, 0.5)
					frameRoot.Size = UDim2.fromScale(1, 1)
				end
				local pages: { any } = {}
				for index, rel in ipairs(clip.pages) do
					local _, content = loadPilotAsset(ctx.basePath, rel)
					if content == nil then
						frameRoot:Destroy()
						return { failed = true, reason = "cutscene page content failed: " .. tostring(rel) }
					end
					local image = Instance.new("ImageLabel")
					image.Name = "Page" .. tostring(index)
					image.BackgroundTransparency = 1
					image.BorderSizePixel = 0
					image.ImageContent = content
					image.ImageTransparency = 1 - (cue.opacity or 1)
					image.Position = UDim2.fromScale(0, 0)
					image.Size = UDim2.fromScale(1, 1)
					image.ZIndex = 2
					image.Visible = false
					image.ImageRectSize = Vector2.new(clip.frameSize[1], clip.frameSize[2])
					image.ScaleType = if cue.stretch then Enum.ScaleType.Stretch else Enum.ScaleType.Fit
					image.Parent = frameRoot
					pages[index] = image
				end
				frameRoot.Visible = false
				local surface = nil
				if cue.composition == "background" then
					local okSurface, target = pcall(stageFilmSurface, ctx)
					if okSurface and target then
						surface = target
					else
						table.insert(compositionLimits, cue.path .. ": screen overlay; depth behind 3D actors unavailable")
					end
				end
				frameRoot.Parent = surface or container
				local audioUri = if cue.muted then nil else select(1, loadPilotAsset(ctx.basePath, clip.audio))
				local audio: any = nil
				if type(audioUri) == "string" and audioUri ~= "" then
					local okSound, sound = pcall(function()
						local s = Instance.new("Sound")
						s.Name = "StageCueCutsceneAudio"
						s.SoundId = audioUri
						s.Volume = if cue.muted then 0 elseif cue.volume ~= nil then math.clamp(cue.volume, 0, 1)
							elseif cue.preRoll then 0.48 else 1
						s.Looped = false
						s.Parent = container
						return s
					end)
					if okSound and sound ~= nil then
						audio = sound
						table.insert(preload, sound)
						table.insert(soundSamples, sound)
					end
				end
				return {
					mode = "cutscene",
					obj = frameRoot,
					clip = clip,
					pages = pages,
					frame = -1,
					page = 0,
					audio = audio,
				}
			end
			local content = loadLocalContent(ctx.basePath, cue.path)
			if content == nil then
				return { failed = true }
			end
			if cue.kind == "video" then
				local v = Instance.new("VideoFrame")
				v.Name = "StageCueVideo"
				v.Size = UDim2.fromScale(1, 1)
				v.BackgroundTransparency = 1
				v.ZIndex = 2
				v.VideoContent = content
				v.Volume = if cue.muted then 0 elseif cue.volume ~= nil then math.clamp(cue.volume, 0, 1)
					elseif cue.preRoll then 0.48 else 1
				v.Looped = cue.loop
				v.Visible = false
				v.Parent = container
				return { mode = "rawvideo", obj = v }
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
				im.ScaleType = if cue.stretch then Enum.ScaleType.Stretch else Enum.ScaleType.Fit
			else
				im.AnchorPoint = Vector2.new(0.5, 0.5)
				im.Position = UDim2.fromScale(0.5, 0.5)
				im.Size = UDim2.fromScale(1, 1)
				im.ScaleType = if cue.stretch then Enum.ScaleType.Stretch else Enum.ScaleType.Fit
			end
			if cue.sheet ~= nil then im.ImageRectSize = Vector2.new(cue.sheet[1], cue.sheet[2]) end
			im.Visible = false
			im.Parent = container
			return { mode = "image", obj = im }
		end)
		if ok and type(rec) == "table" and rec.failed ~= true and rec.obj ~= nil then
			rec.cue = cue
			if rec.mode == "cutscene" then
				for _, image in ipairs(rec.pages) do
					warmImage(image, rec.obj)
					table.insert(preload, image)
					table.insert(samples, image)
				end
			elseif rec.mode == "image" then
				warmImage(rec.obj, container)
				table.insert(preload, rec.obj)
				table.insert(imageSamples, rec.obj)
			end
			table.insert(objs, rec)
		else
			failed += 1
			if #cueErrors < 4 then
				if ok and type(rec) == "table" then
					table.insert(
						cueErrors,
						"cue "
							.. tostring(cue.kind)
							.. " asset load failed: "
							.. tostring(cue.cutscene or cue.path)
							.. tostring(rec.reason and (" (" .. tostring(rec.reason) .. ")") or "")
					)
				else
					table.insert(cueErrors, "cue " .. tostring(cue.kind) .. " error: " .. tostring(rec))
				end
			end
		end
	end
	-- Warm the playback labels themselves to avoid a blank first frame.
	if #preload > 0 then
		local contentProvider = game:GetService("ContentProvider")
		if contentProvider ~= nil then
			pcall(function()
				contentProvider:PreloadAsync(preload)
			end)
		end
		local deadline = os.clock() + 6
		repeat
			local missing = 0
			for _, sample in ipairs(samples) do
				if sample.Parent ~= nil and not sample.IsLoaded then
					missing += 1
				end
			end
			for _, sample in ipairs(imageSamples) do
				if sample.Parent ~= nil and not sample.IsLoaded then missing += 1 end
			end
			for _, sound in ipairs(soundSamples) do
				if sound.Parent ~= nil and not sound.IsLoaded then
					missing += 1
				end
			end
			if missing == 0 or not ctx.alive or os.clock() >= deadline then
				break
			end
			task.wait(0.03)
		until false
	end
	local preloadedPages = 0
	for _, sample in ipairs(samples) do
		if sample.IsLoaded then
			preloadedPages += 1
		end
	end
	local preloadedSounds = 0
	for _, sound in ipairs(soundSamples) do
		if sound.IsLoaded then
			preloadedSounds += 1
		end
	end
	local preloadedImages = 0
	for _, sample in ipairs(imageSamples) do
		if sample.IsLoaded then preloadedImages += 1 end
	end
	for _, saved in ipairs(warmedImages) do
		local image = saved.image
		image.Visible = false
		image.Position, image.Size, image.AnchorPoint = saved.position, saved.size, saved.anchor
		image.ImageTransparency = saved.transparency
		image.Parent = saved.parent
	end
	warmup:Destroy()
	if type(ctx.rep.stageScene) == "table" then
		ctx.rep.stageScene.cuesFailed = failed
		ctx.rep.stageScene.backgroundSurface = ctx.filmPlane ~= nil
		ctx.rep.stageScene.compositionLimits = if #compositionLimits > 0 then compositionLimits else nil
		if #samples > 0 then
			ctx.rep.stageScene.cutscenePagesTotal = #samples
			ctx.rep.stageScene.cutscenePagesPreloaded = preloadedPages
		end
		if #soundSamples > 0 then
			ctx.rep.stageScene.cutsceneSoundsTotal = #soundSamples
			ctx.rep.stageScene.cutsceneSoundsPreloaded = preloadedSounds
		end
		ctx.rep.stageScene.imagesTotal = #imageSamples
		ctx.rep.stageScene.imagesPreloaded = preloadedImages
	end
	if #cueErrors > 0 and type(ctx.rep.stageScene) == "table" then
		ctx.rep.stageScene.cueErrors = cueErrors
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

local function prepareStageSurroundings(ctx: any)
	local stage = ctx.soloStage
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
end

-- ---------------------------------------------------------------------------
-- Pilot cutscene (Game Guardians): pre-song cutscene pages and dialogue audio
-- read from the workspace pilot/cutscene folder, shown over the ordinary 3D
-- StageMaps room (GuardianStage -> GuardianRed). Fails soft: a missing
-- cutscene starts the song directly; missing media shows a notice and starts
-- the song.
-- ---------------------------------------------------------------------------

local function newPilotScreenGui(playerGui: any, name: string, displayOrder: number): any
	local gui = Instance.new("ScreenGui")
	gui.Name = name
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true
	gui.DisplayOrder = displayOrder
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.Parent = playerGui
	return gui
end

loadPilotAsset = function(rootPath: string, rel: any): (string?, any)
	if not isSafeRel(rel) or type(getcustomassetFn) ~= "function" then
		return nil, nil
	end
	local okUri, uri = pcall(getcustomassetFn, joinPath(rootPath, rel))
	if not okUri or type(uri) ~= "string" or uri == "" then
		return nil, nil
	end
	local okContent, content = pcall(function()
		return Content.fromUri(uri)
	end)
	if not okContent then
		return uri, nil
	end
	local isContent = false
	pcall(function()
		isContent = typeof(content) == "Content"
	end)
	if not isContent then
		return uri, nil
	end
	return uri, content
end

local function setPilotAttr(ctx: any, name: string, value: any)
	local gui = ctx.pilotNoticeGui
	if gui ~= nil and gui.Parent ~= nil then
		pcall(function()
			gui:SetAttribute(name, value)
		end)
	end
end

local function setPilotMediaError(ctx: any, message: string)
	local state = ctx.pilotState
	if state ~= nil then
		state.mediaError = message
		if state.notice ~= nil and state.notice.Parent ~= nil then
			state.notice.Text = message
			state.notice.Visible = true
		end
	end
	local info = type(ctx.introInfo) == "table" and ctx.introInfo or ctx.pilotInfo
	local report = type(info) == "table" and info.report or nil
	if type(report) == "table" then
		report.mediaError = message
	end
	setPilotAttr(ctx, "MediaError", message)
	if ctx.pilotNoticeGui ~= nil and ctx.pilotNoticeGui.Parent ~= nil then
		pcall(function()
			ctx.pilotNoticeGui:SetAttribute("MediaError", message)
		end)
	end
end

local function clearPilotIntro(ctx: any)
	local state = ctx.pilotState
	if state ~= nil then
		state.active = false
		state.postRollActive = false
		if state.inputConn ~= nil then
			pcall(function()
				state.inputConn:Disconnect()
			end)
			state.inputConn = nil
		end
		if state.audio ~= nil then
			local audio = state.audio
			pcall(function()
				audio:Stop()
			end)
			pcall(function()
				audio:Destroy()
			end)
			state.audio = nil
		end
		state.audioDevice = nil
		state.audioWire = nil
		if state.introContainer ~= nil then
			pcall(function()
				state.introContainer:Destroy()
			end)
			state.introContainer = nil
		end
		state.pages = {}
		state.pageSamples = {}
	end
	if ctx.pilotIntroGui ~= nil then
		pcall(function()
			ctx.pilotIntroGui:Destroy()
		end)
		ctx.pilotIntroGui = nil
	end
	setPilotAttr(ctx, "IntroActive", false)
end

local function clearPilotStage(ctx: any)
	clearPilotIntro(ctx)
	local state = ctx.pilotState
	if state ~= nil and state.warmup ~= nil then
		pcall(function()
			state.warmup:Destroy()
		end)
		state.warmup = nil
	end
	if ctx.pilotNoticeGui ~= nil then
		pcall(function()
			ctx.pilotNoticeGui:Destroy()
		end)
		ctx.pilotNoticeGui = nil
	end
	ctx.pilotState = nil
end

local function createPilotAudio(state: any, rootPath: string, clip: any): boolean
	local uri, content = loadPilotAsset(rootPath, clip.audio)
	state.audioUri = uri
	state.audioContent = content
	if uri == nil and content == nil then
		return false
	end
	local ok = pcall(function()
		local dialogue = Instance.new("AudioPlayer")
		state.audio = dialogue
		dialogue.Name = "PilotDialogue"
		dialogue.Volume = 0.48
		local assigned = false
		if content ~= nil then
			assigned = pcall(function()
				dialogue.Asset = content
			end)
		end
		if not assigned then
			if uri ~= nil then
				local okStr = pcall(function()
					dialogue.Asset = uri
				end)
				if not okStr then
					error("pilot audio asset assign failed")
				end
			else
				error("pilot audio asset missing")
			end
		end
		local device = Instance.new("AudioDeviceOutput")
		device.Parent = dialogue
		local wire = Instance.new("Wire")
		wire.SourceInstance = dialogue
		wire.TargetInstance = device
		wire.Parent = device
		state.audioDevice = device
		state.audioWire = wire
		dialogue.Parent = game:GetService("SoundService")
		dialogue.Ended:Connect(function()
			state.ended = true
		end)
	end)
	if not ok then
		if state.audio ~= nil then
			local audio = state.audio
			pcall(function()
				audio:Destroy()
			end)
		end
		state.audio = nil
		state.audioDevice = nil
		state.audioWire = nil
		return false
	end
	return true
end

local function updatePilotCutsceneFrame(ctx: any, elapsedMs: number)
	local state = ctx.pilotState
	if state == nil or state.clip == nil or state.introContainer == nil then
		return
	end
	local clip = state.clip
	local frame = math.clamp(math.floor(elapsedMs * clip.fps / 1000), 0, clip.frameCount - 1)
	if frame == state.frame then
		return
	end
	local cells = clip.cols * clip.rows
	local cell = frame % cells
	local page = frame // cells + 1
	local image = state.pages[page]
	if image == nil then
		return
	end
	image.ImageRectOffset =
		Vector2.new((cell % clip.cols) * clip.frameSize[1], (cell // clip.cols) * clip.frameSize[2])
	image.Visible = true
	if not image.IsLoaded then
		return
	end
	for index, other in pairs(state.pages) do
		if index ~= page and other ~= nil then
			other.Visible = false
		end
	end
	state.frame = frame
	setPilotAttr(ctx, "CutsceneFrame", frame + 1)
	setPilotAttr(ctx, "CutscenePage", page)
	local info = type(ctx.introInfo) == "table" and ctx.introInfo or ctx.pilotInfo
	local report = type(info) == "table" and info.report or nil
	if type(report) == "table" then
		report.cutsceneFrame = frame + 1
		report.cutscenePage = page
	end
end

local function preparePilotCutscene(ctx: any): boolean
	local info = type(ctx.introInfo) == "table" and ctx.introInfo or ctx.pilotInfo
	if type(info) ~= "table" or type(info.cutscene) ~= "table" then
		return false
	end
	local report = info.report
	local rootPath = info.rootPath
	local clip = info.cutscene
	local localPlayer = game:GetService("Players").LocalPlayer
	if localPlayer == nil then
		return false
	end
	local playerGui = localPlayer:FindFirstChild("PlayerGui")
	if playerGui == nil then
		return false
	end
	for _, name in ipairs({ "PFNPilotIntro", "PFNPilotNotice" }) do
		local old = playerGui:FindFirstChild(name)
		if old ~= nil then
			pcall(function()
				old:Destroy()
			end)
		end
	end
	local noticeGui = newPilotScreenGui(playerGui, "PFNPilotNotice", 160)
	ctx.pilotNoticeGui = noticeGui
	noticeGui:SetAttribute("IntroActive", false)
	noticeGui:SetAttribute("Finished", false)
	noticeGui:SetAttribute("Stopped", false)
	noticeGui:SetAttribute("SongMs", 0)
	local notice = Instance.new("TextLabel")
	notice.Name = "MediaStatus"
	notice.BackgroundColor3 = Color3.fromHex("10151D")
	notice.BackgroundTransparency = 0
	notice.BorderSizePixel = 0
	notice.AnchorPoint = Vector2.new(0.5, 0.5)
	notice.Position = UDim2.fromScale(0.5, 0.86)
	notice.Size = UDim2.fromScale(0.8, 0.08)
	notice.Font = Enum.Font.GothamBold
	notice.TextColor3 = Color3.fromHex("F3F7FC")
	notice.Text = ""
	notice.TextScaled = true
	notice.TextWrapped = true
	notice.ZIndex = 1
	notice.Visible = false
	local noticeCap = Instance.new("UITextSizeConstraint")
	noticeCap.MaxTextSize = 18
	noticeCap.MinTextSize = 8
	noticeCap.Parent = notice
	notice.Parent = noticeGui
	local introGui = newPilotScreenGui(playerGui, "PFNPilotIntro", 150)
	ctx.pilotIntroGui = introGui
	local state: any = {
		info = info,
		clip = clip,
		preload = {},
		failedPreloads = 0,
		missingSamples = 0,
		pages = {},
		pageSamples = {},
		preloadedPages = 0,
		notice = notice,
		introContainer = nil,
		skipButton = nil,
		inputConn = nil,
		audio = nil,
		audioDevice = nil,
		audioWire = nil,
		audioReady = false,
		ended = false,
		active = false,
		frame = -1,
		skipRequested = false,
		mediaError = nil,
		warmup = nil,
	}
	ctx.pilotState = state
	local warmup = Instance.new("Frame")
	warmup.Name = "Warmup"
	warmup.BackgroundTransparency = 1
	warmup.BorderSizePixel = 0
	warmup.Size = UDim2.fromOffset(3, 3)
	warmup.Position = UDim2.fromScale(0.5, 0.5)
	warmup.ZIndex = 1
	warmup.Parent = noticeGui
	state.warmup = warmup
	local introContainer = Instance.new("Frame")
	introContainer.Name = "PilotIntro"
	introContainer.BackgroundColor3 = Color3.new(0, 0, 0)
	introContainer.BorderSizePixel = 0
	introContainer.Position = UDim2.fromScale(0, 0)
	introContainer.Size = UDim2.fromScale(1, 1)
	introContainer.ZIndex = 1
	introContainer.Visible = false
	introContainer.Parent = introGui
	state.introContainer = introContainer
	for index, rel in ipairs(clip.pages) do
		local _, content = loadPilotAsset(rootPath, rel)
		if content ~= nil then
			local image = Instance.new("ImageLabel")
			image.Name = "Page" .. tostring(index)
			image.BackgroundTransparency = 1
			image.BorderSizePixel = 0
			image.ImageContent = content
			image.Position = UDim2.fromScale(0, 0)
			image.Size = UDim2.fromScale(1, 1)
			image.ZIndex = 1
			image.ImageTransparency = 0.98
			image.Visible = true
			image.ImageRectSize = Vector2.new(clip.frameSize[1], clip.frameSize[2])
			image.ScaleType = Enum.ScaleType.Fit
			image.Parent = warmup
			state.pages[index] = image
			table.insert(state.preload, image)
			table.insert(state.pageSamples, { image = image, sample = image, page = index })
		end
	end
	local skip = Instance.new("TextButton")
	skip.Name = "Skip"
	skip.Text = "Skip intro  [X]"
	skip.Font = Enum.Font.GothamBold
	skip.TextColor3 = Color3.fromHex("F3F7FC")
	skip.BackgroundColor3 = Color3.fromHex("10151D")
	skip.BorderSizePixel = 0
	skip.TextScaled = true
	local skipCap = Instance.new("UITextSizeConstraint")
	skipCap.MaxTextSize = 18
	skipCap.MinTextSize = 8
	skipCap.Parent = skip
	skip.AnchorPoint = Vector2.new(1, 1)
	skip.Position = UDim2.fromScale(0.98, 0.98)
	skip.Size = UDim2.fromOffset(170, 36)
	skip.ZIndex = 2
	skip.Parent = introContainer
	skip.Activated:Connect(function()
		state.skipRequested = true
	end)
	state.skipButton = skip
	createPilotAudio(state, rootPath, clip)
	local ContentProvider = game:GetService("ContentProvider")
	local okPreload = true
	local preloadErr: any = nil
	if ContentProvider ~= nil and #state.preload > 0 then
		okPreload, preloadErr = pcall(function()
			ContentProvider:PreloadAsync(state.preload, function(_, status)
				if status ~= Enum.AssetFetchStatus.Success then
					state.failedPreloads += 1
				end
			end)
		end)
	end
	local deadline = os.clock() + 5
	local missing = 0
	repeat
		missing = 0
		if state.warmup ~= nil then
			for _, sample in ipairs(state.warmup:GetChildren()) do
				if sample:IsA("ImageLabel") and not sample.IsLoaded then
					missing += 1
				end
			end
		end
		if missing == 0 or not ctx.alive then
			break
		end
		if os.clock() >= deadline then
			break
		end
		task.wait(0.03)
	until false
	state.missingSamples = missing
	local preloadedPages = 0
	for _, entry in ipairs(state.pageSamples) do
		if entry.sample ~= nil and entry.sample.IsLoaded then
			preloadedPages += 1
		end
	end
	state.preloadedPages = preloadedPages
	report.preloadedPages = preloadedPages
	setPilotAttr(ctx, "PreloadedPages", preloadedPages)
	report.failedPreloads = state.failedPreloads
	report.missingSamples = missing
	for _, image in pairs(state.pages) do
		image.Visible = false
		image.ImageTransparency = 0
		image.Parent = introContainer
	end
	if state.warmup ~= nil then
		pcall(function()
			state.warmup:Destroy()
		end)
		state.warmup = nil
	end
	if not okPreload then
		state.preloadError = tostring(preloadErr)
		setPilotMediaError(ctx, "Some media could not load. Playback may be incomplete.")
	end
	if state.audio ~= nil then
		local readyBy = os.clock() + 2
		while not state.audio.IsReady and os.clock() < readyBy and ctx.alive do
			task.wait(0.03)
		end
	end
	local audioReady = state.audio ~= nil and state.audio.IsReady == true
	state.audioReady = audioReady
	report.audioReady = audioReady
	local introOk = preloadedPages == clip.pagesTotal and audioReady
	if not introOk then
		clearPilotIntro(ctx)
		setPilotMediaError(ctx, "Intro media could not load. Starting the song.")
		report.introMediaFailed = true
	else
		state.introContainer.Visible = true
		local firstPage = state.pages[1]
		if firstPage ~= nil then
			firstPage.Visible = true
		end
		if firstPage == nil or not firstPage.IsLoaded then
			local pageDeadline = os.clock() + 2
			while (firstPage == nil or not firstPage.IsLoaded) and os.clock() < pageDeadline and ctx.alive do
				task.wait(0.03)
			end
		end
		if firstPage == nil or not firstPage.IsLoaded then
			clearPilotIntro(ctx)
			setPilotMediaError(ctx, "Intro media could not load. Starting the song.")
			report.introMediaFailed = true
			introOk = false
		end
	end
	report.introReady = introOk
	report.active = true
	report.rootPath = rootPath
	report.pagesTotal = clip.pagesTotal
	report.mediaError = state.mediaError
	report.introActive = false
	report.cutscene = {
		fps = clip.fps,
		durationMs = clip.durationMs,
		frameCount = clip.frameCount,
		cols = clip.cols,
		rows = clip.rows,
		pages = clip.pagesTotal,
	}
	return true
end

local function runPilotIntro(ctx: any)
	local state = ctx.pilotState
	local info = type(ctx.introInfo) == "table" and ctx.introInfo or ctx.pilotInfo
	local report = type(info) == "table" and info.report or nil
	if not ctx.alive or activeCtx ~= ctx then
		if type(report) == "table" then
			report.introActive = false
			report.introCancelled = true
		end
		clearPilotIntro(ctx)
		return
	end
	if state == nil or state.introContainer == nil or state.audio == nil or state.clip == nil then
		if type(report) == "table" then
			report.introActive = false
		end
		return
	end
	local clip = state.clip
	state.active = true
	state.frame = -1
	state.ended = false
	state.skipRequested = false
	state.introContainer.Visible = true
	setPilotAttr(ctx, "IntroActive", true)
	if type(report) == "table" then
		report.introActive = true
		report.introSkipped = false
		report.introEnded = false
		report.introCancelled = false
		report.postRollActive = false
		report.postRollElapsedMs = 0
		report.postRollCompleted = false
		report.postRollCancelled = false
	end
	local inputService = game:GetService("UserInputService")
	if inputService ~= nil then
		local okConn, conn = pcall(function()
			return inputService.InputBegan:Connect(function(input: any)
				if not state.active or state.skipRequested then
					return
				end
				local key = input.KeyCode
				if key == Enum.KeyCode.X or key == Enum.KeyCode.ButtonR2 then
					state.skipRequested = true
				end
			end)
		end)
		if okConn then
			state.inputConn = conn
		end
	end
	local okPlay, playErr = pcall(function()
		state.audio.TimePosition = 0
		state.audio:Play()
	end)
	if not okPlay then
		state.active = false
		clearPilotIntro(ctx)
		setPilotMediaError(ctx, "Intro media could not load. Starting the song.")
		if type(report) == "table" then
			report.introActive = false
			report.introMediaFailed = true
			report.introError = tostring(playErr)
		end
		return
	end
	updatePilotCutsceneFrame(ctx, 0)
	local started = os.clock()
	local elapsedMs = 0
	local completed = false
	local tailStart, tailBase = nil, 0
	while state.active and ctx.alive and activeCtx == ctx do
		local okTime, timePos = pcall(function()
			return state.audio.TimePosition
		end)
		if state.ended then
			-- AudioPlayer can reset TimePosition before a final silent video frame.
			if not tailStart then
				tailStart = os.clock()
				tailBase = math.max(elapsedMs, (tonumber(state.audio.TimeLength) or 0) * 1000)
			end
			elapsedMs = tailBase + (os.clock() - tailStart) * 1000
		elseif okTime and type(timePos) == "number" then
			elapsedMs = math.max(0, timePos * 1000)
		end
		if elapsedMs >= clip.durationMs then
			completed = true
			elapsedMs = clip.durationMs
			updatePilotCutsceneFrame(ctx, elapsedMs)
			break
		end
		updatePilotCutsceneFrame(ctx, elapsedMs)
		if state.skipRequested then
			break
		end
		if os.clock() - started > clip.durationMs / 1000 + 5 then
			updatePilotCutsceneFrame(ctx, clip.durationMs)
			elapsedMs = clip.durationMs
			break
		end
		task.wait(math.min(0.02, (clip.durationMs - elapsedMs) / 1000))
	end
	local skipped = state.skipRequested == true
	local cancelled = not ctx.alive or activeCtx ~= ctx or not state.active
	state.active = false
	setPilotAttr(ctx, "IntroActive", false)
	if type(report) == "table" then
		report.introActive = false
		report.introSkipped = skipped
		report.introEnded = completed and not skipped and not cancelled
		report.introCancelled = cancelled
		report.introMs = math.floor(elapsedMs)
	end
	clearPilotIntro(ctx)
	-- Source onEnd waits one second before countdown; Skip and failed playback release immediately.
	local postRollMs = type(info) == "table" and tonumber(info.postRollMs) or 0
	if postRollMs == nil or postRollMs ~= postRollMs or math.abs(postRollMs) == math.huge then postRollMs = 0 end
	postRollMs = math.clamp(postRollMs, 0, 30000)
	if completed and not skipped and not cancelled and postRollMs > 0 then
		local postRollStarted = os.clock()
		local deadline = postRollStarted + postRollMs / 1000
		state.postRollActive = true
		if type(report) == "table" then report.postRollActive = true end
		while ctx.alive and activeCtx == ctx and ctx.pilotState == state and state.postRollActive do
			local remaining = deadline - os.clock()
			if remaining <= 0 then break end
			task.wait(math.min(0.02, remaining))
		end
		local owned = ctx.alive and activeCtx == ctx and ctx.pilotState == state and state.postRollActive
		state.postRollActive = false
		if type(report) == "table" then
			report.postRollActive = false
			report.postRollElapsedMs = math.floor((os.clock() - postRollStarted) * 1000 + 0.5)
			report.postRollCompleted = owned and os.clock() >= deadline
			report.postRollCancelled = not owned
		end
	end
end

local function clearSpriteStage(ctx: any)
	if ctx.spriteConnection ~= nil then
		ctx.spriteConnection:Disconnect()
		ctx.spriteConnection = nil
	end
	if ctx.spriteGui ~= nil then
		pcall(function()
			ctx.spriteGui:Destroy()
		end)
		ctx.spriteGui = nil
	end
	ctx.spriteImages = nil
	ctx.spriteActors = nil
end

local function playSpriteAnimation(ctx: any, side: string, name: string, holdMs: number?): boolean
	local applied = false
	for _, actor in ipairs(ctx.spriteActors or {}) do
		if actor.side == side then
			local animation = actor.entry.animations[name]
			if animation ~= nil then
				actor.name = name
				actor.started = math.max(0, nowMs(ctx))
				actor.holdUntil = actor.started + (holdMs or 0)
				applied = true
			end
		end
	end
	return applied
end

local function spriteAnimationName(note: any, adapters: any): string?
	if note.playAnim == false or note.shouldBeHitted == false or note.hitCausesMiss == true then
		return nil
	end
	local direction = note.forcedAnim or note.dir
	if type(adapters) == "table" and type(adapters.convertNoteAnimToBase) == "function" then
		local ok, converted = pcall(adapters.convertNoteAnimToBase, direction)
		if ok and type(converted) == "string" then
			direction = converted
		end
	end
	local normalized = string.lower(tostring(direction or "")):gsub("^sing", "")
	local names = { left = "singLEFT", down = "singDOWN", up = "singUP", right = "singRIGHT" }
	return names[normalized]
end

local function syncSpriteStage(ctx: any, ms: number)
	for _, actor in ipairs(ctx.spriteActors or {}) do
		local animations = actor.entry.animations
		local idle = "idle" .. (actor.idleSuffix or "")
		if animations[idle] == nil then idle = "idle" end
		local animation = animations[actor.name] or animations[idle]
		if animation == nil or #animation.frames == 0 then continue end
		local elapsed = math.max(0, ms - actor.started)
		local fps = tonumber(animation.fps) or 24
		local count = #animation.frames
		local index = math.floor(elapsed * fps / 1000)
		if not animation.loop and fps > 0 and index >= count and ms >= actor.holdUntil and actor.name ~= idle then
			actor.name, actor.started = idle, ms
			animation = animations[idle] or animation
			count, index = #animation.frames, 0
		end
		if animation.loop then index %= count else index = math.min(index, count - 1) end
		local frame = actor.entry.frames[animation.frames[index + 1]]
		if frame ~= nil then
			for pageIndex, page in ipairs(actor.pages) do
				page.Visible = pageIndex == frame.page
				if page.Visible then
					local rect = frame.rect
					page.ImageRectOffset = Vector2.new(rect[1], rect[2])
					page.ImageRectSize = Vector2.new(rect[3], rect[4])
				end
			end
			actor.root:SetAttribute("Animation", actor.name)
			actor.root:SetAttribute("AnimationFrame", index + 1)
			actor.root:SetAttribute("SpritePage", frame.page)
		end
	end
end

local function createSpriteStage(ctx: any): boolean
	clearSpriteStage(ctx)
	local presentation = ctx.presentation
	if type(presentation) ~= "table" or rawget(presentation, "mode") ~= "sprite-black" then
		return false
	end
	local localPlayer = game:GetService("Players").LocalPlayer
	local playerGui = localPlayer ~= nil and localPlayer:FindFirstChild("PlayerGui") or nil
	if playerGui == nil then
		return false
	end
	local existing = playerGui:FindFirstChild("PFNSpriteStage")
	if existing ~= nil then
		existing:Destroy()
	end
	local gui = Instance.new("ScreenGui")
	gui.Name = "PFNSpriteStage"
	ctx.spriteGui = gui
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true
	gui.DisplayOrder = -1
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.Parent = playerGui
	-- Separate full-viewport black backdrop from the 16:9 sprite canvas so
	-- other aspect ratios stay black edge to edge and the sprite stays centered.
	local background = Instance.new("Frame")
	background.Name = "Black"
	background.Position = UDim2.fromScale(0, 0)
	background.Size = UDim2.fromScale(1, 1)
	background.BackgroundColor3 = Color3.fromRGB(0, 0, 0)
	background.BackgroundTransparency = 0
	background.BorderSizePixel = 0
	background.ZIndex = 1
	background.Parent = gui
	local root = Instance.new("Frame")
	root.Name = "SpriteCanvas"
	root.AnchorPoint = Vector2.new(0.5, 0.5)
	root.Position = UDim2.fromScale(0.5, 0.5)
	root.Size = UDim2.fromOffset(1280, 720)
	root.BackgroundTransparency = 1
	root.BorderSizePixel = 0
	root.ZIndex = 2
	root.Parent = gui
	local camera = workspace.CurrentCamera
	local viewport = camera ~= nil and camera.ViewportSize or Vector2.new(1280, 720)
	local scale = math.min(viewport.X / 1280, viewport.Y / 720)
	if scale <= 0 then
		scale = 1
	end
	local uiScale = Instance.new("UIScale")
	uiScale.Scale = scale
	uiScale.Parent = root
	bindCanvas(ctx, root)
	local images: { any } = {}
	local actors: { any } = {}
	local preload: { any } = {}
	local rawSprites = rawget(presentation, "sprites")
	if type(rawSprites) == "table" then
		for _, entry in ipairs(rawSprites) do
			if type(entry) == "table" then
				local content = loadLocalContent(ctx.basePath, rawget(entry, "path"))
				if content ~= nil then
					local width = tonumber(rawget(entry, "width")) or 1
					local height = tonumber(rawget(entry, "height")) or 1
					if width <= 0 or height <= 0 then
						width, height = 1, 1
					end
					local heightFraction = math.clamp(tonumber(rawget(entry, "heightFraction")) or 0.62, 0.1, 1)
					local targetHeight = heightFraction * 720
					local targetWidth = targetHeight * (width / height)
					local x = tonumber(rawget(entry, "x")) or 0.5
					local y = tonumber(rawget(entry, "y")) or 0.5
					local image = Instance.new("ImageLabel")
					image.Name = "Sprite"
					image.BackgroundTransparency = 1
					image.BorderSizePixel = 0
					image.ImageContent = content
					image.ImageTransparency = 1 - math.clamp(tonumber(rawget(entry, "opacity")) or 1, 0, 1)
					image.AnchorPoint = Vector2.new(0.5, 0.5)
					image.Position = UDim2.fromOffset(x * 1280, y * 720)
					image.Size = UDim2.fromOffset(targetWidth, targetHeight)
					image.ScaleType = Enum.ScaleType.Fit
					image.ZIndex = 2
					image.Parent = root
					if type(entry.pages) == "table" and type(entry.animations) == "table" and type(entry.frames) == "table" then
						local actorRoot = Instance.new("Frame")
						actorRoot.Name = tostring(entry.character or "Actor")
						actorRoot.BackgroundTransparency = 1
						actorRoot.AnchorPoint = image.AnchorPoint
						actorRoot.Position = image.Position
						actorRoot.Size = image.Size
						actorRoot.Parent = root
						local pages = {}
						for _, rel in ipairs(entry.pages) do
							local pageContent = loadLocalContent(ctx.basePath, rel)
							if pageContent == nil then error("Sprite page unavailable: " .. tostring(rel)) end
							local page = image:Clone()
							page.Name = "Page" .. tostring(#pages + 1)
							page.AnchorPoint = Vector2.zero
							page.Position = UDim2.fromScale(0, 0)
							page.Size = UDim2.fromScale(1, 1)
							page.ImageContent = pageContent
							page.ImageTransparency = 0.98
							page.Visible = false
							page.Parent = actorRoot
							table.insert(pages, page)
							table.insert(images, page)
							table.insert(preload, page)
						end
						image:Destroy()
						table.insert(actors, {entry = entry, root = actorRoot, pages = pages, side = entry.side or "R",
							name = "idle", started = 0, holdUntil = 0, idleSuffix = ""})
					else
						table.insert(images, image)
						table.insert(preload, image)
					end
				end
			end
		end
	end
	ctx.spriteGui = gui
	ctx.spriteImages = images
	ctx.spriteActors = actors
	local warmup = Instance.new("Frame")
	warmup.Name = "SpriteWarmup"
	warmup.BackgroundTransparency = 1
	warmup.BorderSizePixel = 0
	warmup.Position = UDim2.fromScale(0.5, 0.5)
	warmup.Size = UDim2.fromOffset(3, 3)
	warmup.Parent = gui
	local samples = {}
	for _, image in ipairs(images) do
		local sample = image:Clone()
		sample.Name = "SpriteSample"
		sample.AnchorPoint = Vector2.zero
		sample.Position = UDim2.fromScale(0, 0)
		sample.Size = UDim2.fromScale(1, 1)
		sample.ImageTransparency = 0.98
		sample.Visible = true
		sample.Parent = warmup
		table.insert(samples, sample)
		table.insert(preload, sample)
	end
	local preloaded = 0
	if #preload > 0 then
		local contentProvider = game:GetService("ContentProvider")
		if contentProvider ~= nil then
			pcall(function()
				contentProvider:PreloadAsync(preload)
			end)
		end
		local deadline = os.clock() + 4
		repeat
			local missing = 0
			for _, sample in ipairs(samples) do
				if sample.Parent ~= nil and not sample.IsLoaded then
					missing += 1
				end
			end
			if missing == 0 or not ctx.alive or os.clock() >= deadline then
				break
			end
			task.wait(0.03)
		until false
		for _, sample in ipairs(samples) do
			if sample.IsLoaded then
				preloaded += 1
			end
		end
	end
	warmup:Destroy()
	for _, image in ipairs(images) do image.ImageTransparency = 0 end
	syncSpriteStage(ctx, 0)
	ctx.spriteConnection = game:GetService("RunService").Heartbeat:Connect(function()
		if ctx.alive and activeCtx == ctx then syncSpriteStage(ctx, nowMs(ctx)) end
	end)
	gui:SetAttribute("SpriteCount", #images)
	gui:SetAttribute("Background", tostring(rawget(presentation, "background") or "#000000"))
	ctx.rep.presentation = {
		mode = "sprite-black",
		sprites = #images,
		preloaded = preloaded,
		animatedActors = #actors,
		gui = gui.Name,
	}
	return #images > 0
end

local function gameplayValue(rows: any, ms: number, fallback: any): any
	local value = fallback
	for _, row in ipairs(rows or {}) do
		if row[1] > ms then break end
		value = row
	end
	return value
end

local SongHealth = {}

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

function SongHealth.update(ctx: any)
	local program = ctx.gameplay.health
	if not ctx.alive or ctx.phase ~= "playing" or not program
		or not (program.updateDrain or program.stepReset or program.beatAssignment or program.gainGate) then return end
	local globals = ctx.refs.globals
	local player = globals.songPlayer
	local ms = nowMs(ctx)
	if ms < 0 then ctx.healthFrame = nil return end
	if type(player) == "table" and player.paused then
		if ctx.healthFrame and ctx.healthFrame.ms ~= ms then ctx.healthFrame = nil end
		return
	end
	ctx.healthFrame = ctx.healthFrame or {}
	local current = globals.getHealthStats().currentHealth
	local result = SongHealth.advance(ctx.healthFrame, program, ms, current)
	if result ~= current then globals.setHealth(result) end
end

function SongHealth.suppressGain(ctx: any, ms: number, current: number): boolean
	local program = ctx.gameplay.health
	if program and program.gainGate then
		local frame = ctx.healthFrame
		if not frame or frame.blocked == nil or frame.ms > ms then
			frame = {ms = ms, blocked = SongHealth.gainBlocked(program.gainGate, ms, current)}
			ctx.healthFrame = frame
		end
		return frame.blocked
	end
	local limit = gameplayValue(ctx.gameplay.gainLimit, ms, nil)
	return limit ~= nil and current > limit[2]
end

local function showCustardFeedback(ctx: any)
	local custard = ctx.gameplay.custard
	if custard == nil then return end
	local root = getEventCanvas(ctx)
	if root == nil then return end
	local label = ctx.custardMessage
	if label == nil or label.Parent == nil then
		label = Instance.new("TextLabel")
		label.Name = "CustardCount"
		label.BackgroundTransparency = 1
		label.BorderSizePixel = 0
		label.Position = UDim2.fromOffset(320, 600)
		label.Size = UDim2.fromOffset(600, 60)
		label.Font = Enum.Font.Arial
		label.TextSize = 28
		label.TextColor3 = Color3.new(1, 1, 1)
		label.TextStrokeColor3 = Color3.new(0, 0, 0)
		label.TextStrokeTransparency = 0
		label.TextXAlignment = Enum.TextXAlignment.Center
		label.TextYAlignment = Enum.TextYAlignment.Center
		label.ZIndex = 20
		label.Parent = root
		ctx.custardMessage = label
	end
	label.Text = `a player has collected {ctx.collected}/{custard.goal} custards`
	label.TextTransparency = 0
	label.TextStrokeTransparency = 0
	label.Visible = true
	ctx.custardFeedbackToken = (ctx.custardFeedbackToken or 0) + 1
	local token = ctx.custardFeedbackToken
	task.delay(2, function()
		if ctx.alive and ctx.custardMessage == label and ctx.custardFeedbackToken == token then
			label.TextTransparency = 1
			label.TextStrokeTransparency = 1
		end
	end)
end

local function syncGameplay(ctx: any, ms: number)
	if ms < 0 then return end
	local rules = ctx.gameplay
	if next(rules) == nil then return end
	local globals = ctx.refs.globals
	local stats = globals.getHealthStats()
	for index, time in ipairs(rules.resetHealth or {}) do
		if ms >= time and not ctx.healthResets[index] then
			globals.setHealth(1)
			ctx.healthResets[index] = true
		end
	end
	local custard = rules.custard
	if custard ~= nil and ms >= custard.ending and ctx.ending == nil then
		ctx.ending = if ctx.collected == custard.goal then "good" else "bad"
		ctx.rep.gameplay.collectedAtDecision = ctx.collected
		if ctx.ending == "bad" then globals.setHealth(0.01) end
		ctx.rep.gameplay.ending = ctx.ending
	end
end

local function restoreGameplayHealth(ctx: any)
	ctx.healthFrame = nil
	for note, previous in pairs(ctx.pendingGains or {}) do
		note.hitHealth = previous
		ctx.pendingGains[note] = nil
	end
	local override = ctx.nativeDrainOverride
	if override ~= nil then
		if ctx.refs.globals.getHealthStats() == override.stats and override.stats.allowHealthDrain == false then
			override.stats.allowHealthDrain = override.before
		end
		ctx.nativeDrainOverride = nil
	end
end

local NoteVisuals = {}

function NoteVisuals.prepare(ctx: any, diff: any, speed: number)
	local source, rules = diff.sourceSha256, ctx.gameplay.gimmicks
	if type(rules) ~= "table" then return end
	local state: any = {rules = {}, owned = {}, labels = {}, targets = {}, speed = speed, key = "PFNNotes:" .. tostring(ctx)}
	local function accept(name: string, digest: string, kind: string, side: string): any
		local rule = rules[name]
		if type(rule) == "table" and rule.type == name and rule.sourceSha256 == digest
			and rule.kind == kind and rule.side == side then return rule end
		return nil
	end
	if source == "505a5a383c938c827e7766b9f88abf070b537a702e25c599049ca2503d85b43a" then
		local rule = accept("CustardNote", "f1908b5994ad38c5b3ff522ac29a0cbc6395d45a34a5946e30de8236e91bb240", "collect", "player")
		if not rule or rule.noAnimation ~= true or rule.headsOnly ~= true or rule.scale ~= 0.7
			or rule.headImage ~= "Assets/Notes/CustardNote.png" or rule.headWidth ~= 152 or rule.headHeight ~= 152
			or type(rule.targets) ~= "table" or #rule.targets ~= 10 then return end
		for _, target in ipairs(rule.targets) do
			if type(target) ~= "table" or type(target[1]) ~= "number" or not (target[1] >= 0 and target[1] < math.huge)
				or type(target[2]) ~= "number" or target[2] % 1 ~= 0 or target[2] < 0 or target[2] > 3
				or state.targets[target[1]] ~= nil then return end
			state.targets[target[1]] = target[2]
		end
		state.rules.CustardNote = rule
	elseif source == "c7119ae2f60f9364c33879cd24934e4784c526d770f6ac3c14b1ffee4782b998" then
		local switch = accept("SwicthYtrolled", "ad58fe18c5af9ebb31983525515dec68189031a341f0db40face2bd03dd8f068", "motion", "both")
		local fast = accept("GoFasttrolled", "36bc91ea08fd84fc3d1824f1c390218368e4a8d569b019906ca2b7764b78bc02", "motion", "both")
		if switch and switch.offsetY == -360 and switch.angle == -360 and switch.returnMs == 950
			and switch.rate == 6 and switch.maxRatio == 1 then state.rules.SwicthYtrolled = switch end
		if fast and fast.offsetY == 4160 and fast.angle == 0 and fast.returnMs == 900
			and fast.rate == 10 and fast.maxRatio == 4 then state.rules.GoFasttrolled = fast end
		state.motion = true
	elseif source == "5955dfa3cdd96f4362672aef0923652304105564aebb2028b905abe7c7c87725" then
		local hash = "62f2d5d3c96dec9803af74d49ab717d5741aca55eb40f75186093b69a8b6a29d"
		for name, kind in pairs({["No Animation"] = "singer", ["GF Sing"] = "appearance"}) do
			local rule = accept(name, hash, kind, "opponent")
			if rule and rule.alpha == 0.3 then state.rules[name] = rule end
		end
		state.singers = {["No Animation"] = "Yellow"}
	elseif source == "4c96dca5a987711e33135b6fa026e75e392878046ba76b001fb964f2c42c3d0a" then
		local rule = accept("No Animation", "a6548fd4d3b49efb5df8c37a796e8fb18e4d7ef7f74e3f5bf270b3494997d621", "appearance", "player")
		if rule and rule.alpha == 1 then state.rules["No Animation"] = rule end
	elseif source == "8e7da24a4c3778b56c787029b57ec436e1f220b1e40a0a945477cba8afba5108"
		or source == "649fd558651b9b108a3e3a11602e40d1ba6137cd0186c1b2013774929fb993b1"
		or source == "08a10594dc0a2a88f38d30a491845cd70533869e01c8e07061432fc4b0d6c8f5" then
		local rule = accept("alt2", "407d8e3ee58e4ca18d0bc3ea149af9a9a144f514b3d143f5eb5dbd7b90264b3b", "singer", "opponent")
		if rule and rule.animSuffix == "-alt2" then state.rules.alt2 = rule end
		state.singers = {alt2 = "dad"}
	elseif source == "30ded999fa318bd7d4ecd945a89b7cff1028f9a91afc1d7a0cc099118fa68f22" then
		state.singers = {["GF Sing"] = "coppa", ["GRIM Sing"] = "grim", ["Kokorate Sing"] = "kokorate"}
		for name in pairs(state.singers) do
			state.rules[name] = accept(name, "2801dedc4576ee7a1b1734c3587ee693023bacc61fdbd991ef1e1ac3c245ccf9", "singer", "player")
		end
	elseif source == "a66249d9f3abe2a830ba5e050ff2e296658bdaa415fe6ccde110800ae234b108" then
		state.singers = {["No Animation"] = "JJ"}
		state.rules["No Animation"] = accept("No Animation", "b0f1ef9cd07596efa85c0316c4ffc0e4ddafade421b7c80021096229c99a6777", "singer", "opponent")
	end
	if next(state.rules) then
		state.report = {bound = 0, active = 0, custardHeads = 0, singerPlays = 0, unavailableSingers = {}}
		ctx.rep.noteVisuals = state.report
		ctx.noteVisuals = state
	end
end

function NoteVisuals.match(state: any, note: any, playerLine: any): any
	local raw = note.rawData
	local rule = type(raw) == "table" and state.rules[raw[4]]
	if not rule or not playerLine or not note.strumLine or type(raw[1]) ~= "number" then return nil end
	local player = note.strumLine == playerLine
	if rule.side ~= "both" and (rule.side == "player") ~= player then return nil end
	if rule.kind == "collect" then
		if note.sustainNote or note.isSustain or raw[3] ~= 0 or note.strumTime ~= raw[1]
			or type(raw[2]) ~= "number" or state.targets[raw[1]] ~= raw[2] % 4 then return nil end
	elseif note.sustainNote and rule.kind == "motion" and rule.holdPolicy ~= "followHead" then
		return nil
	end
	return rule
end

function NoteVisuals.motion(rule: any, remaining: number, speed: number, down: boolean): (number, number)
	if remaining <= 0 or not (speed > 0 and speed < math.huge) then return 0, 0 end
	local window = rule.returnMs / math.max(0.01, speed)
	local weight = 1
	if remaining < window then
		-- Match the rehearsal's song-clock return across seeks, pauses and playback rates.
		local decay = 1 - math.clamp(rule.rate / 60, 0, rule.maxRatio)
		local endWeight = decay ^ (window * 0.06)
		if endWeight >= 1 then return 0, 0 end
		weight = (decay ^ ((window - remaining) * 0.06) - endWeight) / (1 - endWeight)
	end
	return (if down then -rule.offsetY else rule.offsetY) * weight, rule.angle * weight
end

function NoteVisuals.release(state: any, note: any)
	local entry = state.owned[note]
	if not entry then return end
	if entry.silent and note.playAnim == false and not (type(note.rawData) == "table" and note.rawData[4] == "No Animation") then
		note.playAnim = entry.playAnim
	end
	entry.silent = false
	if entry.skin then
		if note.curAnimData == entry.skin then note.curAnimData = entry.beforeSkin end
		if note.contentOverride == state.content then note.contentOverride = entry.override end
		if note.imageColor == entry.white then note.imageColor = entry.color end
		-- The renderer can return Obj to a pool before the next post-update.
		local label = entry.label
		if state.labels[label] == note and label.ImageContent == state.content then
			if label.ImageRectSize == Vector2.zero then label.ImageRectSize = entry.size end
			if label.ImageRectOffset == Vector2.zero then label.ImageRectOffset = entry.offset end
			if label.ImageColor3 == entry.white then label.ImageColor3 = entry.tint end
			label.ImageContent = entry.image
		end
		if state.labels[label] == note then state.labels[label] = nil end
	end
	entry.dy, entry.rotation, entry.opacity = 0, 0, 1
	for channel, fn in pairs(entry.channels) do
		if entry.offsets.get(channel, state.key) == fn then entry.offsets.set(channel, state.key, nil) end
	end
	state.owned[note] = nil
	state.report.active -= 1
end

function NoteVisuals.bind(state: any, note: any, rule: any): any
	local offsets = note.offsets
	if note.Obj and state.labels[note.Obj] then NoteVisuals.release(state, state.labels[note.Obj]) end
	local entry: any = {raw = note.rawData, time = note.rawData[1], tail = not not note.sustainNote, rule = rule, offsets = offsets,
		label = note.Obj, channels = {}, dy = 0, rotation = 0, opacity = 1}
	state.owned[note] = entry
	state.report.active += 1
	state.report.bound += 1
	local function channel(name: string, fn: any)
		if offsets and type(offsets.get) == "function" and type(offsets.set) == "function" and offsets.get(name, state.key) == nil then
			entry.channels[name] = fn
			offsets.set(name, state.key, fn)
		end
	end
	if rule.kind == "collect" then
		entry.silent, entry.playAnim = true, note.playAnim
		note.playAnim = false
		local label, anim = note.Obj, note.curAnimData
		if not state.content or not label or not anim or not anim.Frames or #anim.Frames == 0 then return entry end
		state.labels[label] = note
		local size = Vector2.new(rule.headWidth, rule.headHeight)
		-- Preserve frame count and timing, but never edit the skin's shared animation table.
		local frame = {ImageContent = state.content, Size = Vector2.zero, Offset = Vector2.zero,
			FrameSize = size, RawFrameSize = size, FrameOffset = Vector2.zero, Rotated = false,
			_frameSizeX = size.X, _frameSizeY = size.Y, _rawFrameSizeX = size.X, _rawFrameSizeY = size.Y,
			_frameOffsetX = 0, _frameOffsetY = 0}
		local skin = table.clone(anim)
		skin.Frames = table.create(#anim.Frames, frame)
		skin.ImageContent, skin.FlipX, skin.FlipY = state.content, false, false
		entry.image, entry.size, entry.offset, entry.tint = label.ImageContent, label.ImageRectSize, label.ImageRectOffset, label.ImageColor3
		entry.beforeSkin, entry.override, entry.color = anim, note.contentOverride, note.imageColor
		entry.white, entry.skin = Color3.new(1, 1, 1), skin
		note.curAnimData, note.contentOverride, note.imageColor = skin, state.content, entry.white
		channel("angle", function(base) return if entry.silent then 0 else base end)
		state.report.custardHeads += 1
	elseif rule.kind == "motion" then
		channel("y", function(base) return base + entry.dy end)
		if rule.angle ~= 0 and not note.sustainNote then
			channel("angle", function(base) return base + entry.rotation end)
		end
	elseif rule.alpha == 0.3 or rule.alpha == 1 then
		entry.opacity = rule.alpha
		channel("alpha", function(base) return base * entry.opacity end)
	end
	return entry
end

function NoteVisuals.sync(ctx: any, ms: number)
	local state, globals = ctx.noteVisuals, ctx.refs.globals
	local speed, reduced = state.speed, false
	if state.motion then
		reduced = ctx.reducedMotion == true or game:GetService("GuiService").ReducedMotionEnabled
		if type(globals.getSpeed) == "function" then speed = tonumber(globals.getSpeed()) or speed end
	end
	state.tick = (state.tick or 0) + 1
	for _, note in pairs(globals.Notes or {}) do
		if type(note) ~= "table" or note.alive == false or note._active == false or note.missed
			or note.wasHit or (note.hit and not note.sustainNote) then continue end
		local rule = NoteVisuals.match(state, note, globals.currentStrumline)
		if not rule or (rule.kind == "motion" and reduced) then continue end
		local entry = state.owned[note]
		if rule.kind == "singer" and rule.alpha == nil and not entry then continue end
		if entry and (entry.rule ~= rule or entry.raw ~= note.rawData or entry.time ~= note.rawData[1]
			or entry.tail ~= (not not note.sustainNote)
			or (entry.silent and not entry.skin and state.content and note.Obj and note.curAnimData
				and note.curAnimData.Frames and #note.curAnimData.Frames > 0)
			or entry.label ~= note.Obj or entry.offsets ~= note.offsets or (entry.skin and entry.skin ~= note.curAnimData)) then
			NoteVisuals.release(state, note)
			entry = nil
		end
		if not entry then entry = NoteVisuals.bind(state, note, rule) end
		entry.tick = state.tick
		if rule.kind == "motion" then
			entry.dy, entry.rotation = NoteVisuals.motion(rule, entry.time - ms, speed, note.strumLine.Downscroll == true)
		end
	end
	for note, entry in pairs(state.owned) do
		if entry.tick ~= state.tick then NoteVisuals.release(state, note) end
	end
end

function NoteVisuals.clear(ctx: any)
	local state = ctx.noteVisuals
	if not state then return end
	local failure
	for note in pairs(state.owned) do
		local ok, err = pcall(NoteVisuals.release, state, note)
		if not ok then failure = err end
	end
	if failure then error(failure) end
	ctx.noteVisuals = nil
end

function NoteVisuals.finish(ctx: any)
	local ok, err = pcall(NoteVisuals.clear, ctx)
	if not ok then ctx.rep.noteVisualCleanupError = tostring(err) end
end

function NoteVisuals.sing(ctx: any, state: any, note: any, rule: any)
	local globals = ctx.refs.globals
	local side = note.charSide or note.side
	local actors = {}
	if rule.singer == "coppa" then
		actors = {globals.GFCharacter}
	elseif rule.singer == "dad" and note.strumLine.LinkedCharacter then
		actors = {note.strumLine.LinkedCharacter}
	elseif side and type(globals.getCharacters) == "function" then
		actors = globals.getCharacters(side) or {}
	end
	local name = if rule.singer == "grim" then "golim" elseif rule.singer == "kokorate" then "namasute" else rule.singer
	local direction = spriteAnimationName({dir = note.dir}, globals.Adapters or ctx.refs.modules.Adapters)
	if not direction then return end
	local suffix = if rule.type == "alt2" then "-alt2" else ""
	local clip = direction .. suffix
	for _, actor in pairs(actors) do
		if type(actor.animations) ~= "table" or type(actor.Play) ~= "function" or actor.alive == false then continue end
		if rule.singer ~= "dad" and rule.singer ~= "coppa"
			and not (actor.charModel and actor.charModel.Name == name) then continue end
		local hold = note.sustainNote and rule.holdPolicy == "preferHoldAnimation"
		local key = if hold and actor.animations[clip .. "-hold"] then clip .. "-hold" else clip
		if not actor.animations[key] then continue end
		local track = actor.recentTrack
		if not (hold and track and track.IsPlaying and (track == actor.animations[key] or track == actor.animations[key .. "-loop"])) then
			if actor:Play(key) == false then continue end
			state.report.singerPlays += 1
		end
		if rule.noAnimation == true or rule.type == "alt2" then
			local entry = state.owned[note] or NoteVisuals.bind(state, note, rule)
			if not entry.silent then entry.silent, entry.playAnim = true, note.playAnim end
			note.playAnim = false
		end
		return
	end
	state.report.unavailableSingers[rule.singer] = true
end

function NoteVisuals.hit(state: any, note: any, ctx: any)
	local current = NoteVisuals.match(state, note, ctx.refs.globals.currentStrumline)
	local previous = state.owned[note]
	if previous and (previous.rule ~= current or previous.raw ~= note.rawData or previous.time ~= note.rawData[1]
		or previous.label ~= note.Obj or previous.offsets ~= note.offsets) then
		NoteVisuals.release(state, note)
	end
	if current and current.kind == "collect" then
		if not state.owned[note] then NoteVisuals.bind(state, note, current) end
		note.playAnim = false
	elseif current and current.kind == "singer" and note.shouldBeHitted ~= false and not note.hitCausesMiss
		and not note.missed and state.singers[current.type] == current.singer then
		NoteVisuals.sing(ctx, state, note, current)
	end
end

function NoteVisuals.judge(ctx: any, note: any, fn: any)
	if not ctx.alive or ctx ~= activeCtx then return end
	local ok, err = pcall(fn, ctx.noteVisuals, note, ctx)
	if not ok then ctx.rep.noteVisualError = tostring(err) end
end

local StageCallbacks: any = {}

local function attachGameplayCallbacks(ctx: any): boolean
	local globals = ctx.refs.globals
	local health = ctx.gameplay.health
	ctx.healthCallbacksRequired = (type(health) == "table"
		and (#(health.opponentHit or {}) > 0 or #(health.noteMiss or {}) > 0
			or health.updateDrain ~= nil or health.stepReset ~= nil or health.beatAssignment ~= nil or health.gainGate ~= nil))
		or (type(health) ~= "table" and ctx.gameplay.drain ~= nil) or ctx.gameplay.gainLimit ~= nil
		or ctx.gameplay.custard ~= nil or ctx.gameplay.spaceHeal ~= nil
	local stats = globals.getHealthStats()
	if ctx.nativeDrainOverride == nil then
		ctx.nativeDrainOverride = { stats = stats, before = stats.allowHealthDrain }
	end
	stats.allowHealthDrain = false
	local pack = nil
	for _, candidate in ipairs(upvalueValues(globals.goodHit)) do
		if type(candidate) == "table" and type(rawget(candidate, "_calls")) == "table"
			and type(rawget(candidate, "_registeredFuncs")) == "table" and type(candidate.add) == "function" then
			pack = candidate
			break
		end
	end
	if pack == nil then return false end
	local function applyHealthHandlers(handlers: any, note: any)
		if not handlers or #handlers == 0 then return end
		local ms = nowMs(ctx)
		if (health.updateDrain or health.gainGate) and (ms < 0
			or (type(globals.songPlayer) == "table" and globals.songPlayer.paused)) then return end
		for _, handler in ipairs(handlers) do
			local rawData = note.rawData
			local noteType = if type(rawData) == "table" then rawData[4] else nil
			if handler.headsOnly and note.sustainNote then continue end
			if handler.excludeNoteType ~= nil and noteType == handler.excludeNoteType then continue end
			if handler.excludeOpponentIcon ~= nil then
				local excluded = if health.sourceOpponentIcon ~= nil
					then health.sourceOpponentIcon == handler.excludeOpponentIcon else ctx.opponentSans
				if excluded then continue end
			end
			local row = gameplayValue(handler.amounts, ms, nil)
			local amount = if row ~= nil then row[2] else handler.amount
			local current = globals.getHealthStats().currentHealth
			if type(amount) == "number" and amount ~= 0
				and (handler.stopThreshold == nil or current > handler.stopThreshold) then
				local result = current - amount
				if handler.clampMinimum ~= nil then result = math.max(handler.clampMinimum, result) end
				globals.setHealth(result)
			end
		end
	end
	local function animate(note: any)
		local name = spriteAnimationName(note, globals.Adapters or ctx.refs.modules.Adapters)
		if name == nil then return end
		local conductor = ctx.refs.modules.Conductor
		local bpm = tonumber(conductor.BPM) or tonumber(ctx.bpm) or 100
		local side = note.charSide or note.side or ctx.soloSide
		local singDuration = 4
		for _, actor in ipairs(ctx.spriteActors or {}) do
			if actor.side == side then
				singDuration = tonumber(actor.entry.singDuration) or singDuration
				break
			end
		end
		playSpriteAnimation(ctx, side, name, singDuration * 15000 / bpm)
	end
	local callbacks = {
		onUpdate = function() SongHealth.update(ctx) end,
		onBeatHit = function(beat: number)
			if ctx.alive and ctx.stageCallbacks ~= nil then StageCallbacks.beat(ctx, beat) end
		end,
		onUpdatePost = function()
			if ctx.alive and ctx.noteVisuals and activeCtx == ctx then
				local ok, err = pcall(NoteVisuals.sync, ctx, nowMs(ctx))
				if not ok then
					ctx.rep.noteVisualError = tostring(err)
					NoteVisuals.finish(ctx)
				end
			end
			if ctx.alive and ctx.stageCallbacks ~= nil then StageCallbacks.sync(ctx, nowMs(ctx)) end
		end,
		onPlayerNoteHit = function(note: any)
			if not ctx.alive then return end
			if ctx.noteVisuals then NoteVisuals.judge(ctx, note, NoteVisuals.hit) end
			local successfulHit = note.shouldBeHitted ~= false and note.hitCausesMiss ~= true
			if successfulHit then
				animate(note)
			end
			if not (not note.shouldBeHitted and note.hitCausesMiss) then
				if (ctx.gameplay.gainLimit or (health and health.gainGate)) and type(note.hitHealth) == "number" and note.hitHealth > 0
					and SongHealth.suppressGain(ctx, nowMs(ctx), globals.getHealthStats().currentHealth) then
					ctx.pendingGains[note] = note.hitHealth
					note.hitHealth = 0
					task.defer(function()
						local previous = ctx.pendingGains[note]
						if previous ~= nil then
							note.hitHealth = previous
							ctx.pendingGains[note] = nil
						end
					end)
				end
			end
			local custard = ctx.gameplay.custard
			local rawData = note.rawData
			if successfulHit and custard ~= nil and type(rawData) == "table" and rawData[4] == "CustardNote"
				and type(rawData[1]) == "number" and type(rawData[2]) == "number" and rawData[3] == 0
				and not note.sustainNote and not note.isSustain then
				local key = tostring(rawData[1]) .. ":" .. tostring(rawData[2] % 4)
				if ctx.custardNotes[key] and not ctx.custardTaken[key] then
					local hitMs = nowMs(ctx)
					if hitMs >= custard.ending and not ctx.ending then syncGameplay(ctx, hitMs) end
					ctx.custardTaken[key] = true
					ctx.collected += 1
					local stats = globals.getHealthStats()
					globals.setHealth(math.min(2, stats.currentHealth + custard.heal))
					ctx.rep.gameplay.collected = ctx.collected
					showCustardFeedback(ctx)
				end
			end
		end,
		onPlayerNoteHitPost = function(note: any)
			if ctx.noteVisuals and not note.sustainNote then NoteVisuals.judge(ctx, note, NoteVisuals.release) end
			local previous = ctx.pendingGains[note]
			if previous ~= nil then
				note.hitHealth = previous
				ctx.pendingGains[note] = nil
			end
		end,
		onOpponentNoteHit = function(note: any)
			if not ctx.alive then return end
			if ctx.noteVisuals and (ctx.noteVisuals.singers or ctx.noteVisuals.owned[note]) then
				NoteVisuals.judge(ctx, note, NoteVisuals.hit)
			end
			animate(note)
			if type(health) == "table" then
				applyHealthHandlers(health.opponentHit, note)
			elseif ctx.gameplay.drain ~= nil then
				local drain = gameplayValue(ctx.gameplay.drain, nowMs(ctx), nil)
				local stats = globals.getHealthStats()
				if drain ~= nil and stats.currentHealth > drain[3] then
					globals.setHealth(stats.currentHealth - drain[2])
				end
			end
		end,
		onNoteMiss = function(note: any)
			if ctx.alive and type(health) == "table" then applyHealthHandlers(health.noteMiss, note) end
			if ctx.noteVisuals then NoteVisuals.judge(ctx, note, NoteVisuals.release) end
		end,
	}
	ctx.gameplayPack, ctx.gameplayCallbacks = pack, callbacks
	pack:add(callbacks)
	local spaceHeal = tonumber(ctx.gameplay.spaceHeal)
	if spaceHeal ~= nil and spaceHeal > 0 then
		ctx.gameplayInputConnection = game:GetService("UserInputService").InputBegan:Connect(function(input, processed)
			if processed or not ctx.alive or ctx.phase ~= "playing" or input.KeyCode ~= Enum.KeyCode.Space then
				return
			end
			local stats = globals.getHealthStats()
			local maxHealth = tonumber(stats.maxHealth) or 2
			globals.setHealth(math.min(maxHealth, stats.currentHealth + spaceHeal))
			ctx.rep.gameplay.spaceHeals = (ctx.rep.gameplay.spaceHeals or 0) + 1
		end)
	end
	return true
end

local function psychCharacterSide(value: any): string
	local target = tostring(value or ""):lower()
	if target == "gf" or target == "girlfriend" or target == "2" then return "GF" end
	return if target == "dad" or target == "opponent" or target == "1" then "L" else "R"
end

local function effectCharacters(ctx: any, side: string): { any }
	local globals = ctx.refs.globals
	if side == "GF" then return if globals.GFCharacter ~= nil then {globals.GFCharacter} else {} end
	local getCharacters = rawget(globals, "getCharacters")
	return if type(getCharacters) == "function" then getCharacters(side) or {} else {}
end

local function setImportedIdle(ctx: any, target: any, suffix: any): boolean
	local side = psychCharacterSide(target)
	local idleSuffix = tostring(suffix or "")
	local applied = false
	if ctx.spriteOnly then
		for _, actor in ipairs(ctx.spriteActors or {}) do
			if actor.side == side and actor.entry.animations["idle" .. idleSuffix] ~= nil then
				actor.idleSuffix = idleSuffix
				playSpriteAnimation(ctx, side, "idle" .. idleSuffix, 0)
				applied = true
			end
		end
	else
		ctx.idleChanges = ctx.idleChanges or {}
		for _, actor in pairs(effectCharacters(ctx, side)) do
			local saved = ctx.idleChanges[actor]
			local base = if saved then saved.before else actor.idleName or "Idle"
			local name = base .. idleSuffix
			if type(actor.animations) == "table" and actor.animations[name] ~= nil then
				if saved == nil then saved = {before = actor.idleName}; ctx.idleChanges[actor] = saved end
				saved.applied = name
				actor.idleName = name
				applied = true
			end
		end
	end
	return applied
end

local function captureCharacterTrail(ctx: any, actor: any, side: string, ms: number)
	local okRig, rig = pcall(function() return actor:GetActiveCharacter() end)
	if not okRig or typeof(rig) ~= "Instance" then return end
	local ghost = Instance.new("Model")
	ghost.Name = "Afterimage"
	local parts = {}
	local tint = if side == "L" then Color3.fromRGB(0, 0, 139) else Color3.fromRGB(0, 247, 255)
	for _, part in ipairs(rig:GetDescendants()) do
		if part:IsA("BasePart") and part.Transparency < 1 and #parts < 64 then
			local archivable = part.Archivable
			local ok, clone = pcall(function()
				part.Archivable = true
				return part:Clone()
			end)
			part.Archivable = archivable
			if ok and clone ~= nil then
				-- Only geometry and surface art belong in a frozen afterimage.
				for _, child in ipairs(clone:GetDescendants()) do
					if not (child:IsA("DataModelMesh") or child:IsA("SurfaceAppearance")
						or child:IsA("Decal") or child:IsA("Texture")) then child:Destroy() end
				end
				local objects = clone:GetDescendants()
				table.insert(objects, clone)
				for _, object in ipairs(objects) do
					for _, tag in ipairs(object:GetTags()) do object:RemoveTag(tag) end
				end
				clone.Anchored = true
				clone.CanCollide = false
				clone.CanTouch = false
				clone.CanQuery = false
				clone.CastShadow = false
				clone.Color = tint
				clone.CFrame = part.CFrame
				clone.Transparency = 1 - (1 - part.Transparency) * 0.6
				clone.Parent = ghost
				table.insert(parts, {obj = clone, alpha = 1 - part.Transparency})
			end
		end
	end
	if #parts == 0 then ghost:Destroy(); return end
	if ctx.trailFolder == nil then
		ctx.trailFolder = Instance.new("Folder")
		ctx.trailFolder.Name = "PFNCharacterTrails"
		ctx.trailFolder.Parent = ctx.stageFolder or workspace
	end
	ghost.Parent = ctx.trailFolder
	ctx.trailFrames = ctx.trailFrames or {}
	table.insert(ctx.trailFrames, {obj = ghost, parts = parts, time = ms})
end

local function syncCharacterEffects(ctx: any, ms: number)
	if ctx.beatIdle then
		local conductor = ctx.refs.modules.Conductor
		local beat = conductor and conductor.Beat
		if type(beat) == "number" and beat ~= ctx.lastIdleBeat then
			ctx.lastIdleBeat = beat
			for _, side in ipairs({"L", "R"}) do
				for _, actor in pairs(effectCharacters(ctx, side)) do
					local idle, action = actor.prevIdle, actor.recentTrack
					if idle ~= nil and idle.IsPlaying and (action == nil or not action.IsPlaying) then
						actor:Dance()
					end
				end
			end
		end
	end
	local frames = ctx.trailFrames or {}
	for index = #frames, 1, -1 do
		local frame = frames[index]
		local age = math.floor((ms - frame.time) / 50)
		if age >= 5 or age < 0 then
			frame.obj:Destroy()
			table.remove(frames, index)
		else
			for _, part in ipairs(frame.parts) do part.obj.Transparency = 1 - part.alpha * (0.6 - age * 0.15) end
		end
	end
	if ctx.trailSides ~= nil and (ctx.lastTrailMs == nil or ms < ctx.lastTrailMs or ms - ctx.lastTrailMs >= 50) then
		ctx.lastTrailMs = ms
		for side, enabled in pairs(ctx.trailSides) do
			if enabled then
				for _, actor in pairs(effectCharacters(ctx, side)) do captureCharacterTrail(ctx, actor, side, ms) end
			end
		end
	end
end

local function restoreCharacterEffects(ctx: any)
	for actor, saved in pairs(ctx.idleChanges or {}) do
		if actor.idleName == saved.applied then actor.idleName = saved.before end
	end
	ctx.idleChanges = nil
	ctx.beatIdle = false
	ctx.trailSides = nil
	ctx.trailFrames = nil
	if ctx.trailFolder ~= nil then ctx.trailFolder:Destroy(); ctx.trailFolder = nil end
end

function StageCallbacks.pose(ctx: any, index: number, x: number, y: number, top: number)
	local head = ctx.stageCallbacks.heads[index]
	head.x, head.y, head.top = x, y, top
	head.gui.Size = UDim2.fromScale(239 * 0.02 * x, 286 * 0.02 * y)
	head.gui.StudsOffsetWorldSpace = Vector3.new(0, -(top - 301) * 0.02, 0)
end

function StageCallbacks.beat(ctx: any, beat: number)
	local state = ctx.stageCallbacks
	if nowMs(ctx) < 0 or state.mode == 4 then return end
	state.tick = math.floor(nowMs(ctx) / 80)
	if state.mode == 1 then state.cycle = (state.cycle + 1) % 8
	elseif state.mode == 2 or state.mode == 3 then state.cycle = (state.cycle + 1) % 2 end
	for index = 1, #state.heads do
		if state.mode == 1 then
			local chosen = index - 1 == state.cycle
			StageCallbacks.pose(ctx, index, if chosen then 0.70 else 0.81,
				if chosen then 0.9 else 0.79, if chosen then 288 else 302)
		else
			local chosen = (state.mode == 2 and (index - 1) % 2 == state.cycle)
				or (state.mode == 3 and state.cycle % 2 == 0)
			StageCallbacks.pose(ctx, index, if chosen then 0.75 else 0.85,
				if chosen then 0.85 else 0.75, if chosen then 293 else 309)
		end
	end
	state.root:SetAttribute("Beat", beat)
	state.report.beats = (state.report.beats or 0) + 1
end

function StageCallbacks.restoreActors(state: any)
	for _, saved in ipairs(state.actors or {}) do
		pcall(function() saved.actor:SetPosition(saved.position); saved.actor:Dance() end)
	end
	state.actors = nil
end

function StageCallbacks.sync(ctx: any, ms: number)
	local state = ctx.stageCallbacks
	if ms < 0 then return end
	local tick = math.floor(ms / 80)
	local ticks = math.max(0, tick - state.tick)
	if ticks > 0 then
		local remaining = 0.5 ^ ticks
		for index, head in ipairs(state.heads) do
			StageCallbacks.pose(ctx, index, 0.8 + (head.x - 0.8) * remaining,
				0.8 + (head.y - 0.8) * remaining, 301 + (head.top - 301) * remaining)
		end
		state.tick = tick
	end
	if state.shot ~= nil then
		local elapsed = ms - state.shot
		local frame = math.floor(elapsed * 24 / 1000) + 1
		state.root:SetAttribute("BurstFrame", frame)
		for _, page in ipairs(state.pages) do page.Visible = false end
		local definition = state.definition.burst
		local sequence = definition.animations.boom.frames
		if frame >= 1 and frame <= #sequence then
			local cell = definition.frames[sequence[frame]]
			local page = state.pages[cell.page]
			page.ImageRectOffset = Vector2.new(cell.rect[1], cell.rect[2])
			page.ImageRectSize = Vector2.new(cell.rect[3], cell.rect[4])
			page.Visible = true
		end
		if elapsed >= 400 and state.actors ~= nil then
			local progress = math.clamp((elapsed - 400) / 1000, 0, 1)
			for _, saved in ipairs(state.actors) do
				saved.actor:SetPosition(saved.position + state.left * (7 * (1 - progress)))
			end
			state.report.returnProgress = progress
			if progress == 1 then StageCallbacks.restoreActors(state) end
		end
		if elapsed >= 1400 then state.shot = nil end
	end
end

function StageCallbacks.call(ctx: any, params: any): boolean
	local state = ctx.stageCallbacks
	if state == nil or type(params) ~= "table" then return false end
	local name, argument = params[1], params[2]
	if name == "beatSwitch" and type(argument) == "string"
		and table.find({"0", "1", "2", "3", "4"}, argument) ~= nil then
		state.mode, state.cycle = tonumber(argument), 0
		state.root:SetAttribute("Mode", state.mode)
		state.report.mode = state.mode
		state.report.switches += 1
		return true
	elseif name == "tankShoot" and argument == "" then
		StageCallbacks.restoreActors(state)
		state.shot = nowMs(ctx)
		state.actors = {}
		for _, actor in pairs(effectCharacters(ctx, "L")) do
			local position = actor.currentPos or actor.startPos
			if typeof(position) == "CFrame" and type(actor.SetPosition) == "function" then
				table.insert(state.actors, {actor = actor, position = position})
			end
		end
		state.report.shots += 1
		state.root:SetAttribute("Shots", state.report.shots)
		return true
	end
	return false
end

function StageCallbacks.create(ctx: any)
	local definition = ctx.stageSceneInfo.callbacks
	if type(definition) ~= "table" or definition.kind ~= "firebrand"
		or definition.sourceSha256 ~= "801d1675de4e616bd5296b8765798bb98395177f7e1f57a99517af6080b64c5b"
		or ctx.stageModel == nil then return end
	assert(type(definition.heads) == "table" and #definition.heads == 8, "invalid crowd assets")
	local floor = ctx.stageModel:FindFirstChild("Floor", true)
	assert(floor and floor:IsA("BasePart"), "stage floor unavailable")
	local root = Instance.new("Folder")
	root.Name = "PFNStageCallbacks"
	root.Parent = ctx.stageModel
	local state = {definition = definition, root = root, heads = {}, pages = {},
		mode = 0, cycle = 0, tick = 0, left = -floor.CFrame.RightVector,
		report = {kind = "firebrand", switches = 0, shots = 0, mode = 0,
			characterAnimation = "original tank die/walk clips unavailable on avatar rigs"}}
	ctx.stageCallbacks = state
	ctx.rep.stageCallbacks = state.report
	root:SetAttribute("Mode", 0)
	local preload = {}
	local function billboard(name: string, x: number, y: number, z: number, width: number, height: number): any
		local anchor = Instance.new("Part")
		anchor.Name = name
		anchor.Size = Vector3.new(0.1, 0.1, 0.1)
		anchor.Anchored, anchor.CanCollide, anchor.CanTouch, anchor.CanQuery = true, false, false, false
		anchor.Transparency = 1
		anchor.CFrame = floor.CFrame * CFrame.new(x, floor.Size.Y / 2 + y, z)
		anchor.Parent = root
		local gui = Instance.new("BillboardGui")
		gui.Name = name
		gui.Size = UDim2.fromScale(width, height)
		gui.AlwaysOnTop = false
		gui.LightInfluence = 0
		gui.Adornee = anchor
		gui.Parent = anchor
		return gui
	end
	local function image(parent: any, path: string): any
		local uri = loadLocalContent(ctx.basePath, path)
		assert(uri, "stage callback image unavailable: " .. tostring(path))
		local obj = Instance.new("ImageLabel")
		obj.Name = "Art"
		obj.BackgroundTransparency = 1
		obj.Size = UDim2.fromScale(1, 1)
		obj.ImageContent = uri
		obj.Parent = parent
		table.insert(preload, obj)
		return obj
	end
	for index, path in ipairs(definition.heads) do
		local gui = billboard("Crowd" .. index, (index - 1) * 3.6 - 12.6, 4.5, -6, 3.824, 4.576)
		image(gui, path)
		state.heads[index] = {gui = gui, x = 0.8, y = 0.8, top = 301}
	end
	local burst = billboard("TankBurst", -6, 6, 0, 15.84, 17.08)
	for _, path in ipairs(definition.burst.pages) do
		local obj = image(burst, path)
		obj.Visible = false
		table.insert(state.pages, obj)
	end
	local warmup = billboard("Warmup", 0, 2, 1, 0.03, 0.03)
	local samples = {}
	local homes = {}
	for _, obj in ipairs(preload) do
		table.insert(homes, {obj = obj, parent = obj.Parent, visible = obj.Visible})
		obj.Visible = true
		obj.Parent = warmup
		table.insert(samples, obj)
	end
	pcall(function() game:GetService("ContentProvider"):PreloadAsync(samples) end)
	local deadline = os.clock() + 4
	local ready = 0
	repeat
		ready = 0
		for _, sample in ipairs(samples) do if sample.IsLoaded then ready += 1 end end
		if ready == #samples or not ctx.alive then break end
		task.wait(0.05)
	until os.clock() >= deadline
	for _, saved in ipairs(homes) do
		saved.obj.Visible = saved.visible
		saved.obj.Parent = saved.parent
	end
	warmup.Parent:Destroy()
	state.report.images, state.report.imagesPreloaded = #samples, ready
	root:SetAttribute("ImagesPreloaded", ready)
	root:SetAttribute("Images", #samples)
end

function StageCallbacks.clear(ctx: any)
	local state = ctx.stageCallbacks
	if state == nil then return end
	StageCallbacks.restoreActors(state)
	state.root:Destroy()
	ctx.stageCallbacks = nil
end

local function presentCustomStage(ctx: any): boolean
	local rep = ctx.rep
	local info = ctx.stageSceneInfo
	if info == nil then
		rep.stageScene = { present = false, err = "no-scene-info" }
		return false
	end
	if ctx.spriteOnly then
		ctx.stageClock0 = os.clock()
		rep.stageScene = {
			present = true,
			spriteOnly = true,
			map = info.mapName,
			cuesTotal = #info.cues,
			prerollMs = info.prerollMax,
			changesTotal = 0,
			switches = 0,
		}
		local okCues, cueErr = pcall(createStageCues, ctx)
		if okCues then
			ctx.stageSyncFn = function(now: number)
				syncStageCues(ctx, now)
			end
		else
			ctx.stageCueError = tostring(cueErr)
			rep.stageScene.cuesFailed = "all"
		end
		return true
	end
	if info.mapName == nil then
		rep.stageScene = { present = false, err = info.mapErr or "no-map", cuesTotal = #info.cues }
		return false
	end
	local clone: any = nil
	local ok, err = xpcall(function()
		local built, buildErr, look = buildStageModel(ctx, info.mapName)
		if built == nil then
			error(buildErr or ("stage model unavailable: " .. info.mapName))
		end
		clone = built
		ctx.stageModel = clone
		ctx.stageMapName = info.mapName
		ctx.stageScenery = look
		ctx.rep.stageScenery = if look then {map = info.mapName, emitters = #look.emitters, moving = #look.moving,
			kilns = #look.kilns} else nil
		setStageLighting(ctx, info.mapName)
		prepareStageSurroundings(ctx)
		local stageContent = game:GetService("ContentProvider")
		if stageContent ~= nil then
			pcall(function()
				stageContent:PreloadAsync(clone:GetDescendants())
			end)
		end
		-- Publish the stage report before createStageCues so it can attach
		-- cutscene page/sound preload stats and cue error diagnostics.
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
			prerollMs = info.prerollMax,
			changesTotal = #(info.changes or {}),
			switches = 0,
		}
		local okCues, cueErr = pcall(createStageCues, ctx)
		if okCues then
			ctx.stageSyncFn = function(now: number)
				syncStageCues(ctx, now)
			end
		else
			ctx.stageCueError = tostring(cueErr)
			rep.stageScene.cuesFailed = "all"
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
		restoreStageLighting(ctx)
		restoreStageBackground(ctx)
		restoreLobbyPark(ctx)
		local tb = tostring(err)
		rep.stageScene = { present = false, map = info.mapName, error = tb, trace = string.sub(tb, 1, 900) }
		ctx.presentError = tb
		return false
	end
	return true
end

local function restoreCustomStage(ctx: any)
	restoreStageLighting(ctx)
	ctx.stageScenery = nil
	hideStageCues(ctx)
	clearSpriteStage(ctx)
	ctx.stageSyncFn = nil
	if
		ctx.pilotState ~= nil
		or ctx.pilotIntroGui ~= nil
		or ctx.pilotNoticeGui ~= nil
	then
		setPilotAttr(ctx, "Stopped", true)
		setPilotAttr(ctx, "Finished", true)
		setPilotAttr(ctx, "SongMs", 0)
		for _, attrName in ipairs({
			"CutsceneFrame",
			"CutscenePage",
			"PreloadedPages",
			"MediaError",
			"IntroActive",
		}) do
			setPilotAttr(ctx, attrName, nil)
		end
		clearPilotStage(ctx)
		for _, info in pairs({ ctx.pilotInfo, ctx.preRollInfo }) do
			if type(info) == "table" and type(info.report) == "table" then
				info.report.active = false
				info.report.stopped = true
				info.report.introActive = false
			end
		end
	end
	if ctx.cueContainer ~= nil then
		pcall(function()
			ctx.cueContainer:Destroy()
		end)
		ctx.cueContainer = nil
	end
	ctx.stageCueObjects = nil
	if ctx.filmPlane then
		ctx.filmPlane:Destroy()
		ctx.filmPlane, ctx.filmSurface = nil, nil
	end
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
		local credit = type(ctx.creditInfo) == "table" and ctx.creditInfo or nil
		local defaults = type(ctx.creditDefaults) == "table" and ctx.creditDefaults or nil
		local paperRel = credit and rawget(credit, "paper") or nil
		if paperRel == nil and defaults ~= nil then
			paperRel = rawget(defaults, "paperTemplate")
		end
		local paperContent = paperRel ~= nil and loadLocalContent(ctx.basePath, paperRel) or nil
		if paperContent == nil then
			return false
		end
		if ctx.creditCard ~= nil and ctx.creditCard.Parent ~= nil then
			ctx.creditCard:Destroy()
		end
		if ctx.creditConnection ~= nil then
			pcall(function()
				ctx.creditConnection:Disconnect()
			end)
			ctx.creditConnection = nil
		end

		local tweenService = game:GetService("TweenService")
		local runService = game:GetService("RunService")
		local camera = workspace.CurrentCamera
		local viewport = camera ~= nil and camera.ViewportSize or Vector2.new(1280, 720)
		local scale = math.min(viewport.X / 1280, viewport.Y / 720)
		if scale <= 0 then
			scale = 1
		end
		-- Keep the paper and text aligned in the source's 1280x720 coordinates.
		local root = Instance.new("Frame")
		root.Name = "SongCredit"
		root.BackgroundTransparency = 1
		root.AnchorPoint = Vector2.new(0.5, 0.5)
		root.Position = UDim2.fromScale(0.5, 0.5)
		root.Size = UDim2.fromOffset(1280, 720)
		root.ZIndex = 60
		local uiScale = Instance.new("UIScale")
		uiScale.Scale = scale
		uiScale.Parent = root

		local x = flipped and 830 or 20
		local paper = Instance.new("ImageLabel")
		paper.Name = "Paper"
		paper.BackgroundTransparency = 1
		paper.Position = UDim2.fromOffset(x, 750)
		paper.Size = UDim2.fromOffset(432, 351)
		paper.Rotation = 7
		paper.ScaleType = Enum.ScaleType.Fit
		paper.ImageContent = paperContent
		paper.ZIndex = 61
		paper.Parent = root

		local lines: { string } = {
			tostring(credit and rawget(credit, "artists") or "N/A"),
			tostring(credit and rawget(credit, "charters") or "N/A"),
			tostring(credit and rawget(credit, "coders") or "N/A"),
		}
		local label = Instance.new("TextLabel")
		label.Name = "CreditLines"
		label.BackgroundTransparency = 1
		label.Position = UDim2.fromOffset(x + 72, 966)
		label.Size = UDim2.fromOffset(360, 112)
		label.Font = Enum.Font.RobotoMono
		label.TextSize = 24
		label.TextColor3 = Color3.fromRGB(0, 0, 0)
		label.TextXAlignment = Enum.TextXAlignment.Left
		label.TextYAlignment = Enum.TextYAlignment.Top
		label.TextWrapped = false
		label.Text = table.concat(lines, "\n")
		label.ZIndex = 62
		label.Parent = root

		ctx.creditCard = root
		ctx.creditConnection = runService.Heartbeat:Connect(function()
			if root.Parent == nil or paper.Parent == nil or label.Parent == nil then
				return
			end
			label.Position = UDim2.new(
				paper.Position.X.Scale,
				paper.Position.X.Offset + 72,
				paper.Position.Y.Scale,
				paper.Position.Y.Offset + 216
			)
			label.Rotation = paper.Rotation
		end)

		root.Parent = gui
		bindCanvas(ctx, root)
		paper.Rotation = -10
		tweenService
			:Create(paper, TweenInfo.new(1, Enum.EasingStyle.Quint, Enum.EasingDirection.Out), {
				Position = UDim2.fromOffset(x, 415),
				Rotation = 0,
			})
			:Play()
		task.delay(7, function()
			if root.Parent == nil then
				return
			end
			tweenService
				:Create(paper, TweenInfo.new(1, Enum.EasingStyle.Quint, Enum.EasingDirection.Out), {
					Position = UDim2.fromOffset(x, 750),
				})
				:Play()
			task.delay(1.1, function()
				if root.Parent ~= nil then
					root:Destroy()
				end
				if ctx.creditConnection ~= nil then
					pcall(function()
						ctx.creditConnection:Disconnect()
					end)
					ctx.creditConnection = nil
				end
				if ctx.creditCard == root then
					ctx.creditCard = nil
				end
			end)
		end)
		return true
	end)
	return ok and res == true
end

local function showCenterText(ctx: any, text: string, color: Color3): boolean
	local ok, res = pcall(function()
		local gui = getEventCanvas(ctx)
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
		local gui = getEventCanvas(ctx)
		if gui == nil then
			return false
		end
		if ctx.chatContainer == nil or ctx.chatContainer.Parent == nil then
			local container = Instance.new("Frame")
			container.Name = "Chat"
			container.BackgroundTransparency = 1
			container.AnchorPoint = Vector2.new(0, 1)
			container.Position = UDim2.new(0, 10, 1, -10)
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

local function sourcePlayerAlphaValue(cues: any, ms: number, quadIn: boolean?, lane: number?): number
	if #cues == 0 then return 1 end
	local value, origin, target, started, duration = 1, 1, 1, 0, 0
	local function sample(time: number): number
		if duration <= 0 or time >= started + duration then return target end
		local progress = math.clamp((time - started) / duration, 0, 1)
		local eased = if lane then progress elseif quadIn then progress * progress else math.sin(progress * math.pi / 2)
		return origin + (target - origin) * eased
	end
	for _, cue in ipairs(cues) do
		local time = cue.time + (if lane and cue.alpha == 1 then lane * 100 else 0)
		if time > ms then break end
		value = sample(time)
		origin, target, started, duration = value, cue.alpha, time, cue.duration
	end
	return sample(ms)
end

local LaneEffects = {channels = {"x", "y", "alpha"}}

-- The converter coalesces stacked Stahen0 cues and drops gaz's first argument.
-- Each reviewed chart lists its pulse count and the inclusive ranges at 10% white.
LaneEffects.brightPulses = {
	["5ba5d6a9dcbe6f432e47d500cb806754d60280389f905ebb85b1ca9a351fc054"] = {199, 129, 169},
	["bee7c3253e3f5345341389c667e0a26175d372935b914ff03713e1f294eb5e51"] = {150, 14, 21, 36, 66, 68, 150},
	["309f23b97412275df82b86f6321f105d8a752e5c9ba36ff61e6e8eaa7337425e"] = {500, 39, 194, 255, 474},
	["77f57ab6bfac8d1acfd08f6dc9e82f6e5f8b9cac83c64dc74116840067bad994"] = {270, 63, 100, 223, 261},
	["292b9d393210fb28c4f5f2dd751b1e2f5f76da4a703698d8f104a46adfc61a6a"] = {376, 106, 173, 192, 258, 300, 367},
}

function LaneEffects.pulses(decoded: any, profile: any): any
	local cues = {}
	for _, group in ipairs(decoded.song.events or {}) do
		for _, event in ipairs(group[2] or {}) do
			if event[1] == "Add Camera Zoom" and event[2] == 0.02 and event[3] == 0 then
				table.insert(cues, {t = group[1], alpha = 0.05})
				break
			end
		end
	end
	if #cues ~= profile[1] then return nil end
	table.sort(cues, function(a, b) return a.t < b.t end)
	for i = 2, #profile, 2 do
		for index = profile[i], profile[i + 1] do cues[index].alpha = 0.1 end
	end
	return cues
end

function LaneEffects.plan(ctx: any, diffEntry: any, decoded: any): any
	local rules, source = ctx.gameplay, diffEntry.sourceSha256
	local plan: any = {hideOpponent = rules.hideOpponent == true}
	if rules.centered == true and source == "539d50f35d6849a7df52d3c48f7325af70273815e30e3e4fcef748fdb804c164" then
		plan.playerX = 4
	end
	local wave = rules.laneWave
	if source == "3f25117ba2c81dba2fa948323917d62afefb2f9a678404e2b7eb23ca96f4f879"
		and type(wave) == "table" and type(wave[1]) == "number" and type(wave[2]) == "number"
		and wave[1] >= 0 and wave[1] < wave[2] and wave[2] < math.huge and wave[3] == 10 and wave[4] == 0.25 then
		plan.wave = wave
	end
	local shake = rules.laneShake
	if (source == "b2e35c54c7e60a820a6c207457a2a8e308f0829354f850638aeb3f28d717ebcf"
		or source == "3abd07cb0a85b5a2bd9e3d45ed4da2ad486806f20260287257f6ae50d8dd3b09")
		and type(shake) == "table" and #shake == 4 then
		-- Shatan's last exported zero marks step 1536, when the source switches to 1 in 6.
		local phases, last = {}, -1
		for i, limits in ipairs({{-1, 2, 5}, {-2, 3, 4}, {-3, 5, 2}, {-1, 5, 6}}) do
			local row = shake[i]
			if type(row) ~= "table" or type(row[1]) ~= "number" or not (row[1] > last and row[1] < math.huge)
				or (row[2] ~= limits[2] and not (i == 4 and row[2] == 0)) then break end
			last = row[1]
			phases[i] = {t = last, low = limits[1], high = limits[2], chance = limits[3]}
		end
		if #phases == 4 then plan.shake = phases end
	end
	local profile = LaneEffects.brightPulses[source]
	if rules.lightPulse == true and profile then
		plan.pulses = LaneEffects.pulses(decoded, profile)
		if not plan.pulses then ctx.rep.lightPulseError = "Stahen0 pulse count changed" end
	end
	if plan.hideOpponent or plan.playerX or plan.wave or plan.shake or plan.pulses then return plan end
	return nil
end

function LaneEffects.create(ctx: any): any
	local state: any = {plan = ctx.lanePlan, owned = {}, slots = {}, key = "PFNLanes:" .. tostring(ctx), frame = 0}
	if not (state.plan.hideOpponent or state.plan.wave or state.plan.shake or state.plan.playerX) then return state end
	for i = 0, 7 do
		local slot: any = {dx = 0, dy = 0}
		state.slots[i] = slot
		if i < 4 and state.plan.hideOpponent then
			slot.hidden = true
			slot.alpha = function(base: number) return if slot.hidden then 0 else base end
		else
			if i >= 4 and (state.plan.playerX or state.plan.shake) then
				slot.x = function(base: number) return base + slot.dx end
			end
			if state.plan.wave or (i >= 4 and state.plan.shake) then
				slot.y = function(base: number) return base + slot.dy end
			end
		end
	end
	return state
end

function LaneEffects.sample(ctx: any, state: any, ms: number, reduced: boolean)
	local plan = state.plan
	local wave = plan.wave
	local phase = if not reduced and plan.shake then StageScenery.at(plan.shake, ms) else nil
	local angle = nil
	if not reduced and wave and ms >= wave[1] and ms < wave[2] then
		local bpm = ctx.bpm
		for _, tempo in ipairs(ctx.stageTempo or {}) do
			if tempo.startTime > ms then break end
			bpm = tempo.bpm
		end
		angle = ms / 900 * (bpm / 50)
	end
	-- One shared roll per 60 Hz song tick keeps all four lanes in phase across seeks.
	local tick = math.floor(ms * 60 / 1000)
	local seed = (tick * (tick + 31) + 1) * 48271 % 2147483647
	local function draw(n: number): number
		seed = seed * 48271 % 2147483647
		return math.floor(seed / 2147483647 * n)
	end
	local impulse = phase and draw(phase.chance) == 0
	for i = 0, 7 do
		local slot = state.slots[i]
		slot.dx = if i >= 4 then plan.playerX or 0 else 0
		slot.dy = if angle then wave[3] * math.cos((angle + i * wave[4]) * math.pi) else 0
		if impulse and i >= 4 then
			local count = phase.high - phase.low + 1
			slot.dx += phase.low + draw(count)
			slot.dy += phase.low + draw(count)
		end
	end
end

function LaneEffects.pulse(globals: any, state: any, ms: number, reduced: boolean)
	local cue = if not reduced and (not globals.Settings or globals.Settings.CameraFlash ~= false)
		then StageScenery.at(state.plan.pulses, ms) else nil
	local alpha = if cue then cue.alpha * math.max(0, 1 - (ms - cue.t) / 200) else 0
	if alpha <= 0 or not globals.Underlay then
		if state.flash then state.flash.Visible = false end
		return
	end
	if not state.flash then
		local frame = Instance.new("Frame")
		state.flash = frame
		frame.Name = "PFNStagePulse"
		frame.Size = UDim2.fromScale(1, 1)
		frame.BorderSizePixel = 0
		frame.BackgroundColor3 = Color3.new(1, 1, 1)
		frame.ZIndex = 2
	end
	state.flash.BackgroundTransparency = 1 - alpha
	state.flash.Visible = true
	if state.flash.Parent ~= globals.Underlay then state.flash.Parent = globals.Underlay end
end

function LaneEffects.release(state: any, offsets: any, entry: any)
	for _, channel in ipairs(LaneEffects.channels) do
		local fn = entry.slot[channel]
		if fn and offsets.get(channel, state.key) == fn then offsets.set(channel, state.key, nil) end
	end
	state.owned[offsets] = nil
end

function LaneEffects.sync(ctx: any, state: any, ms: number)
	local globals, plan = ctx.refs.globals, state.plan
	local reduced = ctx.phase ~= "playing" or ctx.reducedMotion == true
		or ((plan.wave or plan.shake or plan.pulses) and game:GetService("GuiService").ReducedMotionEnabled)
	if plan.pulses then
		LaneEffects.pulse(globals, state, ms, reduced)
	end
	if not state.slots[0] then return end
	if plan.wave or plan.shake or plan.playerX then LaneEffects.sample(ctx, state, ms, reduced) end
	state.frame += 1
	-- Notes inherit raw strum.x/y, so each sprite needs exactly one copy of the visual offset.
	for _, group in ipairs({globals.Strums, globals.Notes}) do
		for _, sprite in pairs(group) do
			if type(sprite) ~= "table" or not sprite.strumLine or not globals.currentStrumline then continue end
			local player = sprite.strumLine == globals.currentStrumline
			local lane = (sprite.strum and sprite.strum.lane) or sprite.lane or sprite.noteData
			if not player and plan.hideOpponent then lane = 0 end
			if type(lane) ~= "number" or lane < 0 or lane > 3 then continue end
			local slot = state.slots[lane + (if player then 4 else 0)]
			if not slot or not (slot.alpha or slot.x or slot.y) then continue end
			local offsets = sprite.offsets
			if type(offsets) ~= "table" or type(offsets.set) ~= "function" or type(offsets.get) ~= "function" then
				error("native lane sprite offsets unavailable")
			end
			local entry = state.owned[offsets]
			if not entry or entry.slot ~= slot then
				if entry then LaneEffects.release(state, offsets, entry) end
				entry = {slot = slot}
				state.owned[offsets] = entry
			end
			for _, channel in ipairs(LaneEffects.channels) do
				if slot[channel] and offsets.get(channel, state.key) == nil then
					offsets.set(channel, state.key, slot[channel])
				end
			end
			entry.frame = state.frame
		end
	end
	for offsets, entry in pairs(state.owned) do
		if entry.frame ~= state.frame then LaneEffects.release(state, offsets, entry) end
	end
end

function LaneEffects.clear(state: any)
	-- A failed removal can be retried after the results screen opens.
	for _, slot in pairs(state.slots) do slot.dx, slot.dy, slot.hidden = 0, 0, false end
	if state.flash then state.flash:Destroy(); state.flash = nil end
	for offsets, entry in pairs(state.owned) do LaneEffects.release(state, offsets, entry) end
end

function LaneEffects.releaseAlpha(state: any, keepFrame: number?)
	for offsets, entry in pairs(state.owned) do
		if entry.frame == keepFrame then continue end
		if offsets.get("alpha", state.key) == entry.factor then
			offsets.set("alpha", state.key, nil)
		end
		state.owned[offsets] = nil
	end
end

local RenderedZoom = {}

function LaneEffects.finish(ctx: any)
	local state = ctx.sourcePlayerAlpha
	if not state then return end
	state.enabled = false
	local ok, err = pcall(function()
		if state.zoom then RenderedZoom.release(state.zoom, true) end
		if state.lanes then LaneEffects.clear(state.lanes); state.lanes = nil end
		LaneEffects.releaseAlpha(state)
	end)
	if not ok then ctx.rep.laneCleanupError = tostring(err) end
end

function RenderedZoom.prepare(ctx: any): any
	local cues = ctx.renderedZoom
	if cues == nil then return nil end
	local midnight = ctx.zoomChartHash == "afb01488c574644b38f080231ab8f4240f2766205548987db3e5113da9f9bba5"
	local yuh = ctx.zoomChartHash == "7d322deb0381541b0973b70594c584e72db34dac10987a1a175bbbca07ef4acf"
	assert((midnight or yuh) and type(cues) == "table" and #cues > 0 and #cues <= 35, "invalid zoom track")
	local last = -1
	for _, cue in ipairs(cues) do
		assert(type(cue) == "table" and type(cue.time) == "number" and cue.time >= 0
			and cue.time >= last and cue.time < math.huge, "invalid zoom time")
		last = cue.time
		if midnight then
			assert(#cues == 1 and cue.time == 0 and cue.op == "intro" and cue.ease == "cubeInOut"
				and cue.sourceSha256 == "5e99ed9d8334cd6d90f71cf8f38656f7888d73c89c6af8492d90f5c06bb01307"
				and cue.start == 0.5 and cue.target == 1.333333 and cue.secondsPerLeg == 10
				and cue.returnToDefault == true, "invalid intro zoom")
		else
			assert(cue.sourceSha256 == "c503b98ebf3070cd5e8a52ea0cbdeda282a0862d1baf07d07540fe6483629e9f"
				and (cue.op == "killTest" or (cue.op == "testZoom" and cue.ease == "cubeOut"
					and cue.target == 1.0875 and cue.hudDelta == 0.01305 and cue.suspendBop == true
					and type(cue.seconds) == "number" and math.abs(cue.seconds - 1/9) < 1e-8
					and (cue.cancelAt == nil or (type(cue.cancelAt) == "number" and cue.cancelAt >= cue.time
						and cue.cancelAt <= cue.time + cue.seconds * 1000)))), "invalid transient zoom")
		end
	end
	local getCamera = ctx.refs.globals.getCamera
	assert(type(getCamera) == "function", "rendered camera unavailable")
	local world, hud = getCamera("camGame"), getCamera("camHUD")
	assert(type(world) == "table" and type(world.zoom) == "number" and type(world.defaultZoom) == "number"
		and (midnight or (type(hud) == "table" and type(hud.zoom) == "number")), "missing camera zoom")
	return {cues = cues, world = world, hud = hud, getCamera = getCamera, index = 0}
end

function RenderedZoom.release(state: any, restore: boolean)
	local function release(camera: any, base: any, last: any, bop: any)
		if bop ~= nil and camera.cameraBeatZoom == 0 then camera.cameraBeatZoom = bop end
		if restore and last ~= nil and camera.zoom == last then camera.zoom = base end
	end
	release(state.world, state.worldBase, state.lastWorld, state.worldBop)
	release(state.hud, state.hudBase, state.lastHud, state.hudBop)
	state.worldBop, state.hudBop = nil, nil
	state.lastWorld, state.lastHud = nil, nil
	state.current = nil
end

function RenderedZoom.sync(state: any, ms: number, reduced: boolean)
	local world, hud = state.world, state.hud
	if reduced or state.getCamera("camGame") ~= world or state.getCamera("camHUD") ~= hud then
		RenderedZoom.release(state, true)
		state.index = 0
		return
	end
	local cues, index = state.cues, state.index
	if index > 0 and ms < cues[index].time then
		RenderedZoom.release(state, true)
		index = 0
	end
	while cues[index + 1] and cues[index + 1].time <= ms do index += 1 end
	state.index = index
	local cue = cues[index]
	if not cue then return end
	local intro = cue.op == "intro"
	if cue.op == "killTest" or (cue.cancelAt and ms >= cue.cancelAt) then
		-- A separate pulse can arrive on the same frame as killTest.
		if state.current then RenderedZoom.release(state, false) end
		return
	end
	local duration = if intro then cue.secondsPerLeg * 2000 else cue.seconds * 1000
	local elapsed = ms - cue.time
	if state.current ~= cue then
		if state.current then RenderedZoom.release(state, false) end
		if elapsed >= duration then return end
		state.current, state.worldBase, state.returnZoom = cue, world.zoom, nil
		if not intro then
			state.hudBase = hud.zoom
			state.worldBop, state.hudBop = world.cameraBeatZoom, hud.cameraBeatZoom
			if state.worldBop ~= nil then world.cameraBeatZoom = 0 end
			if state.hudBop ~= nil then hud.cameraBeatZoom = 0 end
		end
	end
	local t = math.clamp(elapsed / duration, 0, 1)
	if intro then
		local returning = t >= 0.5
		if returning and state.returnZoom == nil then state.returnZoom = world.defaultZoom end
		local from = if returning then cue.target else cue.start
		local to = if returning then state.returnZoom else cue.target
		local u = if returning then 2*t - 1 else 2*t
		local progress = if u < 0.5 then 4*u^3 else 1 - 4*(1-u)^3
		state.lastWorld = from + (to - from) * progress
	else
		local progress = 1 - (1-t)^3
		state.lastWorld = state.worldBase + (cue.target - state.worldBase) * progress
		state.lastHud = state.hudBase + cue.hudDelta * progress
		hud.zoom = state.lastHud
	end
	world.zoom = state.lastWorld
	if t >= 1 then RenderedZoom.release(state, false) end
end

local function syncSourcePlayerAlpha(ctx: any)
	local state = ctx.sourcePlayerAlpha
	if state == nil or not state.enabled then return end
	local ms = nowMs(ctx)
	if state.zoom then
		RenderedZoom.sync(state.zoom, if ctx.phase == "preparing" then 0 else math.max(0, ms), ctx.reducedMotion == true)
	end
	if state.lanes then LaneEffects.sync(ctx, state.lanes, ms) end
	if #state.cues == 0 and #state.hudCues == 0 then return end
	state.value = sourcePlayerAlphaValue(state.cues, math.max(0, ms))
	if state.stagger then
		for lane=0,3 do state.stagger[lane]=sourcePlayerAlphaValue(state.cues, ms, false, lane) end
	end
	state.hudValue = sourcePlayerAlphaValue(state.hudCues, ms, true)
	local globals = ctx.refs.globals
	state.frame += 1
	table.clear(state.banks)
	for _, strum in pairs(globals.Strums or {}) do
		if type(strum) == "table" and type(strum.strumLine) == "table" then
			state.banks[strum.strumLine] = true
		end
	end
	for _, collection in ipairs({globals.Strums or {}, globals.Notes or {}}) do
		for _, sprite in pairs(collection) do
			if type(sprite) ~= "table" or not state.banks[sprite.strumLine] then continue end
			local offsets = sprite.offsets
			if type(offsets) ~= "table" or type(offsets.set) ~= "function" or type(offsets.get) ~= "function" then
				error("native sprite alpha offsets unavailable")
			end
			local entry = state.owned[offsets]
			if not entry then
				-- Shared notes inherit raw receptor alpha. Render each sprite's combined factor once.
				entry = {factor = function(base: number): number
					if not state.enabled or not ctx.alive or activeCtx ~= ctx then return base end
					local side = if sprite.strumLine == globals.currentStrumline then state.value else 1
					if state.stagger and sprite.strumLine == globals.currentStrumline then
						local lane = (sprite.strum and sprite.strum.lane) or sprite.lane or sprite.noteData
						side = state.stagger[lane] or state.stagger[0]
					end
					return base * state.hudValue * side
				end}
				state.owned[offsets] = entry
			end
			entry.frame = state.frame
			if offsets.get("alpha", state.key) == nil then offsets.set("alpha", state.key, entry.factor) end
		end
	end
	LaneEffects.releaseAlpha(state, state.frame)
end

local function restoreSourcePlayerAlpha(ctx: any)
	local state = ctx.sourcePlayerAlpha
	if state == nil then return end
	state.enabled = false
	if state.zoom then RenderedZoom.release(state.zoom, true) end
	if state.lanes then LaneEffects.clear(state.lanes) end
	if state.pack ~= nil then
		state.pack:remove(state.callbacks)
		state.pack = nil
	end
	LaneEffects.releaseAlpha(state)
	ctx.sourcePlayerAlpha = nil
end

local function prepareSourcePlayerAlpha(ctx: any): (boolean, string?)
	if ctx.sourcePlayerAlpha ~= nil then return true, nil end
	local cues, hudCues = {}, {}
	local stagger = false
	for _, item in ipairs(ctx.timeline or {}) do
		local hud = item.name == "PFN HUD Alpha"
		if not hud and item.name ~= "PFN Player Alpha" then continue end
		local params = item.params
		local invalid = if hud then "invalid source HUD-alpha cue" else "invalid source player-alpha cue"
		if type(params) ~= "table" then return false, invalid end
		if hud then
			if #params ~= 4 or type(params[1]) ~= "number" or type(params[2]) ~= "number"
				or params[3] ~= "quadIn" or params[4] ~= "ef8b754186042adc26e4134d4dc8737af60cc1623ac57a196f7188c7d5e3b05b" then
				return false, invalid
			end
		elseif params[3] == "linearStagger" and params[4] == "9f80029dedca903b5ef97522572ba5aa5b3cd48f00fb6cb7383e9ee308cf0485"
			and (params[1] == 0 or params[1] == 1) and params[2] == params[1] then
			stagger = true
		elseif params[3] ~= "sineOut" or params[4] ~= "c503b98ebf3070cd5e8a52ea0cbdeda282a0862d1baf07d07540fe6483629e9f" then
			return false, invalid
		end
		local alpha, seconds = tonumber(params[1]), tonumber(params[2])
		if alpha == nil or not (alpha >= 0 and alpha <= 1)
			or seconds == nil or not (seconds >= 0 and seconds * 1000 < math.huge)
			or type(item.time) ~= "number" or not (item.time >= 0 and item.time < math.huge) then
			return false, invalid
		end
		table.insert(if hud then hudCues else cues, {time = item.time, alpha = alpha, duration = seconds * 1000})
	end
	if #cues == 0 and #hudCues == 0 and not ctx.lanePlan then
		if ctx.renderedZoom ~= nil then return false, "zoom track requires an existing update path" end
		return true, nil
	end
	local globals = ctx.refs.globals
	if type(globals.currentStrumline) ~= "table" or type(globals.Strums) ~= "table" or type(globals.Notes) ~= "table" then
		return false, "native player strumline/sprites unavailable"
	end
	local pack = nil
	for _, candidate in ipairs(upvalueValues(globals.goodHit)) do
		if type(candidate) == "table" and type(rawget(candidate, "_calls")) == "table"
			and type(rawget(candidate, "_registeredFuncs")) == "table"
			and type(candidate.add) == "function" and type(candidate.remove) == "function" then
			if pack ~= nil and pack ~= candidate then return false, "ambiguous native update pack" end
			pack = candidate
		end
	end
	if pack == nil then return false, "native update pack unavailable" end
	local state: any = {enabled = true, cues = cues, value = 1, hudCues = hudCues, hudValue = 1,
		owned = {}, banks = {}, frame = 0, key = "PFNPlayerAlpha:" .. tostring(ctx)}
	if stagger then state.stagger = {} end
	state.zoom = RenderedZoom.prepare(ctx)
	if ctx.lanePlan then state.lanes = LaneEffects.create(ctx) end
	ctx.sourcePlayerAlpha = state
	state.callbacks = {onUpdate = function()
		if state.enabled and ctx.alive and activeCtx == ctx then syncSourcePlayerAlpha(ctx) end
	end}
	state.pack = pack
	local ok, err = pcall(function()
		pack:add(state.callbacks)
		syncSourcePlayerAlpha(ctx)
	end)
	if not ok then
		restoreSourcePlayerAlpha(ctx)
		return false, tostring(err)
	end
	return true, nil
end

local function dispatchTimelineItem(ctx: any, item: any)
	local counts = ctx.counts
	if item.kind == "oppHit" then
		return
	end

	local name = item.name
	local params = item.params
	if name == "PFN Player Alpha" or name == "PFN HUD Alpha" then
		local ok, err = prepareSourcePlayerAlpha(ctx)
		if ok then
			counts.eventsFired += 1
		else
			counts.eventsFailed += 1
			if name == "PFN HUD Alpha" then ctx.rep.hudAlphaError = err else ctx.rep.playerAlphaError = err end
		end
		return
	end
	if name == "Alt Idle Animation" then
		if setImportedIdle(ctx, params[1], params[2]) then
			counts.eventsFired += 1
		else
			counts.unsupportedEvents += 1
			counts.unsupportedNames[name] = true
		end
		return
	end
	if name == "PFN Beat Idle" then
		ctx.beatIdle = params[1] == "true"
		ctx.lastIdleBeat = ctx.refs.modules.Conductor.Beat
		counts.eventsFired += 1
		return
	end
	if name == "PFN Character Trail" then
		ctx.trailSides = {L = (tonumber(params[1]) or 0) > 0, R = (tonumber(params[2]) or 0) > 0}
		counts.eventsFired += 1
		return
	end
	if name == "PFN Stage Call" then
		local ok, applied = pcall(StageCallbacks.call, ctx, params)
		if ok and applied then counts.eventsFired += 1
		elseif not ok then counts.eventsFailed += 1
		else counts.unsupportedEvents += 1; counts.unsupportedNames[name] = true end
		return
	end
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
		if ctx.spriteOnly then
			if playSpriteAnimation(ctx, psychCharacterSide(p2), tostring(p1), 0) then
				counts.eventsFired += 1
			else
				counts.unsupportedEvents += 1
				counts.unsupportedNames[name] = true
			end
			return
		end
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
		local side = psychCharacterSide(targetName)
		if side == "GF" then
			counts.characterGfSkipped = (counts.characterGfSkipped or 0) + 1
			return
		end
		local iconKey = newChar
		if type(ctx.characterIcons) == "table" and ctx.characterIcons[newChar:lower()] ~= nil then
			iconKey = tostring(ctx.characterIcons[newChar:lower()])
		end
		local iconRel: any = nil
		local swap: any = nil
		for _, entry in ipairs(ctx.swapIcons or {}) do
			if tostring(entry.character):lower() == newChar:lower() then swap = entry; break end
		end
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
		if swap ~= nil and type(swap.iconPath) == "string" then iconRel = swap.iconPath end
		local content = iconRel ~= nil and loadLocalContent(ctx.basePath, iconRel) or nil
		local loadIconFn = rawget(ctx.refs.globals, "loadIcon")
		if content ~= nil and type(loadIconFn) == "function" then
			local meta: any = {
				Asset = content,
				Size = Vector2.new(if swap then swap.iconWidth or 150 else 150, if swap then swap.iconHeight or 150 else 150),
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
	local heartbeat = game:GetService("RunService").Heartbeat
	while ctx.alive and activeCtx == ctx and (ctx.phase == "playing" or ctx.phase == "finishing") do
		local now = nowMs(ctx)
		if now >= 0 then
			syncGameplay(ctx, now)
			while idx <= #timeline and timeline[idx].time <= now do
				dispatchTimelineItem(ctx, timeline[idx])
				idx += 1
			end
			if not ctx.characterEffectsFailed then
				local okEffects, errEffects = pcall(syncCharacterEffects, ctx, now)
				if not okEffects then
					ctx.characterEffectsFailed = true
					ctx.rep.characterEffectsError = tostring(errEffects)
				end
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
		heartbeat:Wait()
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
	if ctx.forcedMiddlescroll and rawget(dataTable, "Middlescroll") == true then
		rawset(dataTable, "Middlescroll", saved.Middlescroll)
	end
	rawset(dataTable, "MedalAutoclip", saved.MedalAutoclip)
	rawset(dataTable, "AutomaticBotplay", saved.AutomaticBotplay)
	rawset(dataTable, "SVChanges", saved.SVChanges)
	rawset(dataTable, "OpponentIcon", saved.OpponentIcon)
	rawset(dataTable, "OpponentIconPack", saved.OpponentIconPack)
	rawset(dataTable, "HideCharacters", saved.HideCharacters)
	ctx.settingsRestored = true
	return rawget(dataTable, "FakeOpponentInput") == saved.FakeOpponentInput
		and rawget(dataTable, "DisableOpponentStrums") == saved.DisableOpponentStrums
		and rawget(dataTable, "MedalAutoclip") == saved.MedalAutoclip
		and rawget(dataTable, "AutomaticBotplay") == saved.AutomaticBotplay
		and rawget(dataTable, "SVChanges") == saved.SVChanges
		and rawget(dataTable, "OpponentIcon") == saved.OpponentIcon
		and rawget(dataTable, "OpponentIconPack") == saved.OpponentIconPack
		and rawget(dataTable, "HideCharacters") == saved.HideCharacters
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
	step("gameplay-callbacks", function()
		if ctx.gameplayPack ~= nil and ctx.gameplayCallbacks ~= nil then
			ctx.gameplayPack:remove(ctx.gameplayCallbacks)
		end
		ctx.gameplayPack, ctx.gameplayCallbacks = nil, nil
		if ctx.gameplayInputConnection ~= nil then
			ctx.gameplayInputConnection:Disconnect()
			ctx.gameplayInputConnection = nil
		end
		ctx.custardFeedbackToken = (ctx.custardFeedbackToken or 0) + 1
		for _, connection in ipairs(ctx.layoutConnections or {}) do connection:Disconnect() end
		ctx.layoutConnections = nil
	end)
	step("gameplay-health", function()
		restoreGameplayHealth(ctx)
	end)
	step("note-visuals", function()
		if ctx.noteVisuals then NoteVisuals.clear(ctx) end
	end)
	step("source-player-alpha", function()
		restoreSourcePlayerAlpha(ctx)
	end)
	step("solo-board", function()
		restoreSoloBoard(ctx)
	end)
	step("character-effects", function()
		restoreCharacterEffects(ctx)
	end)
	step("stage-callbacks", function()
		StageCallbacks.clear(ctx)
	end)
	step("stage-glow", function()
		restoreStageGlow(ctx)
	end)
	step("camera-zoom-completion", function()
		restoreCameraZoomCompletion(ctx)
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
		if ctx.audioOverridden then
			local entry = ctx.audioOverrideEntry
			if type(entry) == "table" and rawget(entry, "Audio") == ctx.appliedAudio then
				rawset(entry, "Audio", ctx.prevAudio)
			end
			ctx.audioOverridden = false
			ctx.audioOverrideEntry, ctx.appliedAudio = nil, nil
		end
		if ctx.countdownOverrideEntry ~= nil then
			rawset(ctx.countdownOverrideEntry, "Countdown", ctx.prevRegistryCountdown)
			ctx.countdownOverrideEntry = nil
		end
	end)
	step("custom-overlay", function()
		if ctx.creditConnection ~= nil then
			pcall(function()
				ctx.creditConnection:Disconnect()
			end)
			ctx.creditConnection = nil
		end
		ctx.creditCard = nil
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
	-- A failed cleanup keeps the guard owned until a successful retry.
	step("namecall-guard", function()
		for name, status in pairs(report) do
			if name ~= "namecall-guard" and type(status) == "string" and string.sub(status, 1, 5) == "FAIL:" then
				error("cleanup incomplete; retaining namecall guard")
			end
		end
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
	if ctx.stopInProgress then
		rep.stage = "busy"
		rep.err = "Cleanup is already running for this song"
		M.lastReport = rep
		return rep
	end
	if ctx.phase == "preparing" or ctx.phase == "finishing" then
		rep.stage = "busy"
		rep.err = "Wait for startup/finish to return, then retry stop()"
		M.lastReport = rep
		return rep
	end
	ctx.phase = "cleaning"
	ctx.stopInProgress = true
	local okCleanup, cleanup = pcall(doTeardown, ctx)
	ctx.stopInProgress = false
	if not okCleanup then
		rep.stage = "cleanup-incomplete"
		rep.err = tostring(cleanup)
		M.lastReport = rep
		return rep
	end
	rep.cleanup = cleanup
	rep.ok = cleanup.ok == true
	rep.counts = ctx.counts
	rep.soloBoard = ctx.rep.soloBoard
	rep.avatars = ctx.rep.avatars
	rep.stageScene = ctx.rep.stageScene
	rep.pilot = ctx.rep.pilot
	if rep.ok and activeCtx == ctx then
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
	elseif not rep.ok then
		rep.stage = "cleanup-incomplete"
		rep.err = "one or more cleanup steps failed; stop() may be retried"
	else
		rep.stage = "stopped"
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
			if ctx.noteVisuals then NoteVisuals.finish(ctx) end
			LaneEffects.finish(ctx)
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
			if ctx.noteVisuals then NoteVisuals.finish(ctx) end
			LaneEffects.finish(ctx)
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

local function loadImportedSongWithTempo(ctx: any, ...: any): ...any
	local conductor = ctx.refs.modules.Conductor
	local original = conductor.mapBPMChanges
	assert(type(original) == "function", "Conductor.mapBPMChanges unavailable")
	local ownerThread = coroutine.running()
	local wrapper: any
	wrapper = function(chart: any, ...: any): ...any
		local initialStep = conductor.StepCrochet
		local results = table.pack(original(chart, ...))
		if ctx.alive and coroutine.running() == ownerThread and conductor.mapBPMChanges == wrapper
			and type(chart.bpmChanges) == "table" then
			local rows = conductor.BPMChangeMap
			local previousTime, cumulativeStep, stepLength = 0, 0, initialStep
			local anchors = {}
			for index, row in ipairs(rows) do
				assert(type(stepLength) == "number" and stepLength > 0 and stepLength < math.huge,
					"Invalid native tempo step length")
				assert(type(row.songTime) == "number" and row.songTime >= previousTime and row.songTime < math.huge,
					"Native tempo rows are not ordered finite song times")
				cumulativeStep += (row.songTime - previousTime) / stepLength
				anchors[index] = cumulativeStep
				previousTime, stepLength = row.songTime, row.stepCrochet
			end
			local changed = 0
			for index, row in ipairs(rows) do
				if math.abs(row.stepTime - anchors[index]) > 0.0000001 then changed += 1 end
				row.stepTime = anchors[index]
			end
			ctx.tempoMapCorrections = (ctx.tempoMapCorrections or 0) + changed
		end
		return table.unpack(results, 1, results.n)
	end
	conductor.mapBPMChanges = wrapper
	local results = table.pack(pcall(ctx.refs.loadSong, ...))
	if conductor.mapBPMChanges == wrapper then conductor.mapBPMChanges = original end
	if not results[1] then error(results[2], 0) end
	return table.unpack(results, 2, results.n)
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

local function prepareNativeCountdown(ctx: any): (boolean, string?)
	local localPlayer = game:GetService("Players").LocalPlayer
	local gui = localPlayer ~= nil and localPlayer:FindFirstChild("PlayerGui") or nil
	if gui == nil then
		return false, "PlayerGui unavailable for native countdown"
	end
	local storage = game:GetService("ReplicatedStorage")
	local function cached(): any
		local container = gui:FindFirstChild("__AssetContainer")
		local root = container ~= nil and container:FindFirstChild("Countdowns") or nil
		local native = root ~= nil and root:FindFirstChild(NATIVE_COUNTDOWN) or nil
		if native ~= nil then
			return native
		end
		local modules = storage:FindFirstChild("Modules")
		local assets = modules ~= nil and modules:FindFirstChild("Assets") or nil
		root = assets ~= nil and assets:FindFirstChild("Countdowns") or nil
		return root ~= nil and root:FindFirstChild(NATIVE_COUNTDOWN) or nil
	end
	if cached() ~= nil then
		return true, nil
	end
	if guard.active then
		return false, "native countdown must be prepared before the network guard"
	end
	local events = storage:FindFirstChild("Events")
	local engine = events ~= nil and events:FindFirstChild("Engine") or nil
	local request = engine ~= nil and engine:FindFirstChild("RequestEvent") or nil
	if request == nil or not request:IsA("RemoteEvent") then
		return false, "native asset request unavailable"
	end
	-- A blocked AssetReplicator request leaves an empty queue that suppresses retries.
	local ok, err = atGameIdentity(function()
		request:FireServer("Countdowns", NATIVE_COUNTDOWN, {persistentInstance = true})
	end)
	if not ok then
		return false, tostring(err)
	end
	local deadline = os.clock() + 5
	repeat
		if cached() ~= nil then
			return true, nil
		end
		if not ctx.alive then
			return false, "native countdown preparation cancelled"
		end
		task.wait(0.03)
	until os.clock() >= deadline
	return false, "native countdown did not arrive within 5 seconds"
end

local function installCountdownAssets(ctx: any, basePath: string, countdown: any): (boolean, string?)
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
	local stepsMap = rawget(countdown, "steps")
	local stepNames = { "three", "two", "one", "go" }
	local useSteps = type(stepsMap) == "table"
	if useSteps then
		for _, soundKey in ipairs(stepNames) do
			local rel = rawget(stepsMap, soundKey)
			if not (soundKey == "three" and rel == "") and not isSafeRel(rel) then
				useSteps = false
				break
			end
		end
	end
	local atlasUri: any = nil
	local xmlText: any = nil
	if not useSteps then
		local atlasRel = rawget(countdown, "atlas")
		local xmlRel = rawget(countdown, "afternightXml") or rawget(countdown, "xml")
		if not isSafeRel(atlasRel) or not isSafeRel(xmlRel) then
			return false, "unsafe or incomplete countdown assets"
		end
		local okAtlas, uri = pcall(getcustomassetFn, joinPath(basePath, atlasRel))
		if not okAtlas or type(uri) ~= "string" or uri == "" then
			return false, "countdown atlas getcustomasset failed: " .. tostring(uri)
		end
		local okXml, text = readWorkspaceText(joinPath(basePath, xmlRel))
		if not okXml then
			return false, "countdown xml read failed: " .. tostring(text)
		end
		atlasUri = uri
		xmlText = text
	end
	local sounds = rawget(countdown, "sounds")
	if type(sounds) ~= "table" then
		return false, "countdown sounds missing in manifest"
	end
	for _, soundKey in ipairs(stepNames) do
		if not isSafeRel(rawget(sounds, soundKey)) then
			return false, "unsafe countdown sound path for " .. tostring(soundKey)
		end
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
	folder:SetAttribute("Scale", math.clamp(tonumber(rawget(countdown, "scale")) or 0.45, 0.1, 1))
	-- Parent under the container while building so PreloadAsync and IsLoaded
	-- actually see the steps and sounds; move under Countdowns once ready.
	folder.Parent = container
	ctx.countdownFolder = folder
	local steps = {
		{ "Three", "three", "3" },
		{ "Two", "two", "2" },
		{ "One", "one", "1" },
		{ "Go", "go", "Go" },
	}
	local warmup = Instance.new("Frame")
	warmup.Name = "CountdownPreload"
	warmup.BackgroundTransparency = 1
	warmup.BorderSizePixel = 0
	warmup.Size = UDim2.fromOffset(3, 3)
	warmup.Position = UDim2.fromScale(0.5, 0.5)
	warmup.Parent = container
	local preload: { any } = {}
	local imageSamples: { any } = {}
	for _, step in ipairs(steps) do
		local stepName = step[1]
		local soundKey = step[2]
		local value = Instance.new("StringValue")
		value.Name = stepName
		value:SetAttribute("Factor", 1)
		value.Parent = folder
		if useSteps then
			local stepRel = rawget(stepsMap, soundKey)
			if stepRel == "" and soundKey == "three" then
				value.Value = ""
				continue
			end
			-- Static step image: Afternight's non-sprite countdown path.
			-- (XML sprite modules created by the executor fail to require
			-- from the game thread in Frost, so static steps are preferred.)
			local okUri, uri = pcall(getcustomassetFn, joinPath(basePath, stepRel))
			if not okUri or type(uri) ~= "string" or uri == "" then
				folder:Destroy()
				warmup:Destroy()
				return false, "countdown step getcustomasset failed for " .. tostring(soundKey)
			end
			value.Value = uri
			local sample = Instance.new("ImageLabel")
			sample.Name = "StepSample"
			sample.BackgroundTransparency = 1
			sample.Image = uri
			sample.ImageTransparency = 0.98
			sample.Size = UDim2.fromOffset(3, 3)
			sample.Parent = warmup
			table.insert(preload, sample)
			table.insert(imageSamples, sample)
		else
			value.Value = atlasUri
			local xmlMod = Instance.new("ModuleScript")
			xmlMod.Name = "XML"
			local okSrc, errSrc = pcall(function()
				xmlMod.Source = "return " .. string.format("%q", xmlText)
			end)
			if not okSrc then
				folder:Destroy()
				warmup:Destroy()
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
		local okUri, uri = pcall(getcustomassetFn, joinPath(basePath, rel))
		if not okUri or type(uri) ~= "string" or uri == "" then
			folder:Destroy()
			warmup:Destroy()
			return false, "countdown sound getcustomasset failed for " .. tostring(soundKey)
		end
		local sound = Instance.new("Sound")
		sound.Name = soundName
		sound.SoundId = uri
		sound.Volume = 1
		sound.Parent = audioFolder
		table.insert(preload, sound)
	end
	-- Decode step images and audio before loadSong begins the countdown.
	local loadedImages, loadedSounds = 0, 0
	if #preload > 0 then
		local contentProvider = game:GetService("ContentProvider")
		if contentProvider ~= nil then
			pcall(function()
				contentProvider:PreloadAsync(preload)
			end)
		end
		local deadline = os.clock() + 3
		repeat
			local missing = 0
			for _, sample in ipairs(imageSamples) do
				if sample.Parent ~= nil and not sample.IsLoaded then
					missing += 1
				end
			end
			for _, sound in ipairs(preload) do
				if sound:IsA("Sound") and not sound.IsLoaded then
					missing += 1
				end
			end
			if missing == 0 or not ctx.alive or os.clock() >= deadline then
				break
			end
			task.wait(0.03)
		until false
		for _, sample in ipairs(imageSamples) do
			if sample.IsLoaded then
				loadedImages += 1
			end
		end
		for _, sound in ipairs(preload) do
			if sound:IsA("Sound") and sound.IsLoaded then
				loadedSounds += 1
			end
		end
	end
	warmup:Destroy()
	ctx.rep.countdownPreload = {
		steps = #imageSamples,
		stepsLoaded = loadedImages,
		sounds = 4,
		soundsLoaded = loadedSounds,
	}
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
	local difficultyTitle, difficultyArtist = difficultyDisplay(song, diffEntry)
	local rate = 1
	if type(rateArg) == "number" and rateArg >= 0.5 and rateArg <= 2 then
		rate = rateArg
	end
	rep.songId = songKey
	rep.modTitle = displayName(rawget(manifest, "title"), modName)
	rep.songName = displayName(difficultyTitle, songKey)
	if diffEntry.stats and diffEntry.stats.recordingCoversNotes == false then
		rep.recordingMs = diffEntry.stats.recordingMs
		rep.headsBeyondRecording = diffEntry.stats.headsBeyondRecording
	end
	rep.difficulty = diffKey
	rep.rate = rate
	local stageInfo = resolveStageForPlay(modRecord, manifest, song, diffEntry)
	local preRollInfo = resolvePreRollCutscene(stageInfo, basePath)
	local pilotInfo = if preRollInfo and preRollInfo.valid then nil
		else resolvePilotForPlay(manifest, song, diffEntry, basePath)
	if pilotInfo ~= nil then
		rep.pilot = pilotInfo.report
	end
	if preRollInfo ~= nil then
		rep.preRoll = preRollInfo.report
	end
	local introInfo: any = nil
	if pilotInfo ~= nil and pilotInfo.valid == true then
		introInfo = pilotInfo
	elseif preRollInfo ~= nil and preRollInfo.valid == true then
		introInfo = preRollInfo
	end
	local initialMap = stageInfo.mapName
	rep.stageScene = { present = false, map = initialMap, err = stageInfo.mapErr, cuesTotal = #stageInfo.cues }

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
	local countdownKind, countdownChoice = resolveCountdownChoice(song, manifest, diffEntry)
	rep.countdown = {
		kind = countdownKind,
		source = if countdownKind == "custom"
			then tostring((type(countdownChoice) == "table" and rawget(countdownChoice, "source")) or "countdown")
			elseif countdownKind == "skip" then tostring((type(countdownChoice) == "table" and rawget(countdownChoice, "source")) or "song-skip")
			else NATIVE_COUNTDOWN,
	}

	local ctx: any = {
		refs = refs,
		rep = rep,
		modName = modName,
		basePath = basePath,
		modRecord = modRecord,
		countdownKind = countdownKind,
		countdownChoice = countdownChoice,
		songArtist = difficultyArtist,
		presentation = rawget(song, "presentation"),
		spriteOnly = type(rawget(song, "presentation")) == "table"
			and rawget(rawget(song, "presentation"), "mode") == "sprite-black",
		creditInfo = rawget(song, "credits"),
		manifestIcons = rawget(manifest, "icons"),
		characterIcons = rawget(manifest, "characterIcons"),
		swapIcons = rawget(diffEntry, "swapIcons"),
		sections = decodedSong.notes,
		bpm = decodedSong.bpm,
		gameplay = rawget(diffEntry, "gameplay") or {},
		rate = rate,
		healthResets = {},
		custardNotes = {},
		custardTaken = {},
		pendingGains = {},
		collected = 0,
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
		pilotInfo = pilotInfo,
		preRollInfo = preRollInfo,
		introInfo = introInfo,
		skipPreRollCues = introInfo ~= nil and introInfo.valid == true,
		pilotIntroGui = nil,
		pilotNoticeGui = nil,
		pilotState = nil,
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
	StageScenery.prepare(ctx, decoded)
	ctx.renderedZoom, ctx.zoomChartHash = decoded.renderedZoom, diffEntry.sourceSha256
	ctx.lanePlan = LaneEffects.plan(ctx, diffEntry, decoded)
	ctx.rep.gameplay = {collected = 0}
	for _, section in ipairs(ctx.sections) do
		for _, note in ipairs(section.sectionNotes or {}) do
			if note[4] == "CustardNote" and type(note[2]) == "number" and note[3] == 0
				and (note[2] < 4) == section.mustHitSection then
				ctx.custardNotes[tostring(note[1]) .. ":" .. tostring(note[2] % 4)] = true
			end
		end
	end

	local function abort(stage: string, err: any): any
		rep.stage = stage
		rep.err = tostring(err)
		ctx.stopInProgress = true
		ctx.phase = "cleaning"
		local okTeardown, teardown = pcall(doTeardown, ctx)
		ctx.stopInProgress = false
		if not okTeardown then
			rep.stage = "cleanup-incomplete"
			rep.cleanupError = tostring(teardown)
			M.lastReport = rep
			return rep
		end
		rep.teardown = teardown
		if teardown.ok and activeCtx == ctx then
			activeCtx = nil
			M.playing = false
			if not suppressSelectorReopen and type(reopenSoloSelector) == "function" then
				local okReopen, errReopen = reopenSoloSelector(ctx)
				rep.reopenedSelector = okReopen
				if not okReopen then
					rep.reopenErr = errReopen
				end
			end
		elseif not teardown.ok then
			rep.stage = "cleanup-incomplete"
		end
		M.lastReport = rep
		return rep
	end

	-- Cache the game's default assets before local playback blocks asset requests.
	if ctx.countdownKind ~= "skip" then
		local ready, err = prepareNativeCountdown(ctx)
		rep.nativeCountdownReady = ready
		rep.nativeCountdownError = err
		if not ready and ctx.countdownKind == "native" then
			return abort("countdown-unavailable", err)
		end
	end
	-- Nothing below may reach the network.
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
			Middlescroll = rawget(dataTable, "Middlescroll"),
			MedalAutoclip = rawget(dataTable, "MedalAutoclip"),
			AutomaticBotplay = rawget(dataTable, "AutomaticBotplay"),
			SVChanges = rawget(dataTable, "SVChanges"),
			OpponentIcon = rawget(dataTable, "OpponentIcon"),
			OpponentIconPack = rawget(dataTable, "OpponentIconPack"),
			HideCharacters = rawget(dataTable, "HideCharacters"),
		}
		ctx.settingsApplied = true
		rawset(dataTable, "FakeOpponentInput", true)
		-- Keep opponent notes available for callbacks even when the renderer hides them.
		rawset(dataTable, "DisableOpponentStrums", false)
		if ctx.gameplay.centered == true and ctx.savedSettings.Middlescroll ~= true then
			ctx.forcedMiddlescroll = true
			rawset(dataTable, "Middlescroll", true)
		end
		rawset(dataTable, "MedalAutoclip", false)
		rawset(dataTable, "AutomaticBotplay", false)
		rawset(dataTable, "SVChanges", true)
		if ctx.spriteOnly then
			rawset(dataTable, "HideCharacters", true)
		end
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
		ctx.audioOverrideEntry, ctx.appliedAudio = entry, audioInfo
		ctx.audioOverridden = true
		rawset(entry, "Audio", audioInfo)
	end

	local okCountdown, errCountdown = true, nil
	if ctx.countdownKind == "custom" then
		okCountdown, errCountdown = installCountdownAssets(ctx, basePath, ctx.countdownChoice)
	end
	rep.countdownInstalled = okCountdown
	if not okCountdown then
		rep.countdownError = errCountdown
		if not rep.nativeCountdownReady then
			return abort("countdown-unavailable", rep.nativeCountdownError or errCountdown)
		end
		if ctx.countdownFolder ~= nil then
			ctx.countdownFolder:Destroy()
			ctx.countdownFolder = nil
		end
		local entry = rawget(rawget(modRecord.entry, "Songs"), ctx.registryKey)
		ctx.countdownOverrideEntry = entry
		ctx.prevRegistryCountdown = rawget(entry, "Countdown")
		rawset(entry, "Countdown", NATIVE_COUNTDOWN)
		ctx.countdownKind = "native-fallback"
		rep.countdown.kind = "native-fallback"
		rep.countdown.error = errCountdown
	end
	NoteVisuals.prepare(ctx, diffEntry, decodedSong.speed)
	preloadPlayIcons(ctx, song, diffEntry)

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
			return loadImportedSongWithTempo(ctx,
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

	if activeCtx ~= ctx then
		rep.stage = "startup-superseded"
		rep.err = "The preparing song no longer owns the active context"
		return rep
	end
	if not ctx.alive then
		return abort("startup-cancelled", "Song preparation was cancelled before alpha setup")
	end
	local alphaCallOk, alphaReady, alphaError = pcall(prepareSourcePlayerAlpha, ctx)
	rep.sourcePlayerAlphaPrepared = alphaCallOk and alphaReady == true
	if not rep.sourcePlayerAlphaPrepared then
		return abort("source-player-alpha-unavailable", if alphaCallOk then alphaError else alphaReady)
	end

	-- Start avatar/rig preparation before any pre-roll so opponent avatar lookups
	-- and ApplyDescriptionResetAsync finish before the engine Start listener.
	if not installStageGlow(ctx) then rep.stageGlow = {installed = false} end
	rep.cameraZoomCompletion = installCameraZoomCompletion(ctx)
	ctx.avatarPreparing = true
	local presentedBefore, presentBeforeErr = pcall(presentSolo, ctx)
	ctx.soloPresentedBeforeStart = presentedBefore
	if not presentedBefore then
		ctx.rep.presentationError = tostring(presentBeforeErr)
	end

	-- Custom 3D stage + cinematic cues beside the native stage. Purely
	-- cosmetic: any failure leaves the native solo stage untouched.
	local okStage, errStage = pcall(presentCustomStage, ctx)
	if not okStage then
		rep.stageScene = { present = false, error = tostring(errStage) }
	end
	local okCallbacks, errCallbacks = pcall(StageCallbacks.create, ctx)
	if not okCallbacks then
		rep.stageCallbacks = {error = tostring(errCallbacks)}
		StageCallbacks.clear(ctx)
	end
	if ctx.spriteOnly then
		local okSprite, spriteErr = pcall(createSpriteStage, ctx)
		if not okSprite then
			rep.spriteStageError = tostring(spriteErr)
		end
	end

	-- Pilot cutscene: prepare the converted page/audio overlay over the 3D
	-- stage and play it before the engine Start listener. Skipping or natural
	-- end falls straight through to Start; media failure has already cleared
	-- the intro and shown the notice.
	if type(ctx.introInfo) == "table" and ctx.introInfo.valid == true then
		local okPrep, prepErr = pcall(preparePilotCutscene, ctx)
		if not okPrep then
			if type(ctx.introInfo.report) == "table" then
				ctx.introInfo.report.active = false
				ctx.introInfo.report.err = tostring(prepErr)
				ctx.introInfo.report.introMediaFailed = true
			end
			pcall(clearPilotStage, ctx)
		end
	end
	if
		type(ctx.introInfo) == "table"
		and ctx.introInfo.valid == true
		and type(ctx.pilotState) == "table"
		and ctx.pilotState.introContainer ~= nil
	then
		pcall(function()
			local leave = rawget(refs.env, "leaveLoadingState")
			if type(leave) == "function" then
				atGameIdentity(function()
					return leave()
				end)
			end
		end)
		local okIntro, introErr = pcall(runPilotIntro, ctx)
		if not okIntro then
			if type(ctx.introInfo.report) == "table" then
				ctx.introInfo.report.introError = tostring(introErr)
				ctx.introInfo.report.introActive = false
			end
			pcall(clearPilotIntro, ctx)
		end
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

	if ctx.soloPresentedBeforeStart then
		rep.avatarPreload = waitForSoloAvatars(ctx, 8)
	end
	if activeCtx ~= ctx then
		rep.stage = "startup-superseded"
		rep.err = "The preparing song no longer owns the active context"
		return rep
	end
	if not ctx.alive then
		return abort("startup-cancelled", "Song preparation was cancelled before callback attachment")
	end
	local callbacksOk, callbacksResult = pcall(attachGameplayCallbacks, ctx)
	rep.gameplay.callbacksAttached = callbacksOk and callbacksResult == true
	if not callbacksOk then rep.gameplay.callbackError = tostring(callbacksResult) end
	if activeCtx ~= ctx then
		rep.stage = "startup-superseded"
		rep.err = "The preparing song no longer owns the active context"
		return rep
	end
	if not ctx.alive then
		return abort("startup-cancelled", "Song preparation was cancelled before Start")
	end
	if not callbacksOk or (ctx.healthCallbacksRequired and not rep.gameplay.callbacksAttached) then
		return abort("gameplay-callbacks-unavailable", rep.gameplay.callbackError
			or "Imported health mechanics require native callbacks; callback pack was not found")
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
	ctx.avatarPreparing = false
	local presented, presentationErr = true, nil
	if ctx.soloPresentedBeforeStart then
		if ctx.refreshSolo ~= nil then
			presented, presentationErr = pcall(ctx.refreshSolo)
		end
	else
		presented, presentationErr = pcall(presentSolo, ctx)
	end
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
							local durationMs = type(stats) == "table" and (tonumber(stats.recordingMs) or tonumber(stats.durationMs)) or nil
							local rules = if type(d.gameplay) == "table" then d.gameplay else {}
							diffState[key] = {
								name = key,
								BPM = tonumber(rawget(d, "bpm")) or tonumber(rawget(song, "bpm")),
								Keycount = 4,
								Rating = { L = "N/A", R = "N/A" },
								HasEvents = hasEvents,
								HasGimmicks = rules.gimmicks ~= nil or rules.custard ~= nil or rules.spaceHeal ~= nil,
								HasModchart = rules.laneShake ~= nil or rules.laneWave ~= nil or rules.centered == true,
								HasCopyright = false,
								AudioLength = durationMs ~= nil and durationMs / 1000 or nil,
								credits = tostring(d.artist or song.artist or manifest.artist or ""),
							}
						end
					end
				end
				local displayName = tostring(rawget(song, "title") or songIdOf(song, i))
				local firstDiff = type(diffs) == "table" and diffs[1] or nil
				local credits = tostring(song.artist or manifest.artist or "")
				if firstDiff and firstDiff.stats and firstDiff.stats.recordingCoversNotes == false then
					-- Both preview and play look up the original title.
					credits ..= "  /  Short recording"
					for _, details in pairs(diffState) do details.credits ..= "  /  Short recording" end
				end
				table.insert(catSongs, {
					name = displayName,
					pfnId = songIdOf(song, i),
					diffs = diffState,
					credits = credits,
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
		if type(M._installedMods) ~= "table" or next(M._installedMods) == nil then
			restoreFirePatch()
		end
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
		if activeCtx ~= nil then
			return
		end
		if guard.installed and not restoreGuard() then
			error("namecall guard could not be restored")
		end
	end)
	step("global-slot", function()
		if remainingCount > 0 or not allOk then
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
		if not M._reexecCleanup.ok then
			prev._lastReexecCleanup = M._reexecCleanup
			pcall(function()
				if executor[GLOBAL_KEY] == nil then executor[GLOBAL_KEY] = prev end
			end)
			return prev
		end
	end
	pcall(function()
		executor[GLOBAL_KEY] = M
	end)
end

return M
