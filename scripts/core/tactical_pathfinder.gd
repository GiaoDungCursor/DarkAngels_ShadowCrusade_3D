class_name TacticalPathfinder
extends RefCounted

const MAP_WIDTH: int = 18
const MAP_HEIGHT: int = 14
const DIRS_4: Array[Vector2i] = [
	Vector2i(1, 0),
	Vector2i(-1, 0),
	Vector2i(0, 1),
	Vector2i(0, -1)
]


static func is_inside(pos: Vector2i) -> bool:
	return pos.x >= 0 and pos.x < MAP_WIDTH and pos.y >= 0 and pos.y < MAP_HEIGHT


static func manhattan(a: Vector2i, b: Vector2i) -> int:
	return absi(a.x - b.x) + absi(a.y - b.y)


static func get_tile_kind(map_data: Dictionary, tile_overrides: Dictionary, pos: Vector2i) -> String:
	if not is_inside(pos):
		return "wall"
	if tile_overrides.has(pos):
		return str(tile_overrides[pos])
	var layout: Array = map_data.get("layout", [])
	if pos.y < layout.size():
		var row: String = str(layout[pos.y])
		if pos.x < row.length():
			return _char_to_kind(row.substr(pos.x, 1))
	return "floor"


static func _char_to_kind(ch: String) -> String:
	match ch:
		"#":
			return "wall"
		"v":
			return "chasm"
		"b":
			return "bridge"
		"C":
			return "cover"
		"P":
			return "pillar"
		"h":
			return "hazard"
		"O":
			return "objective"
		"B":
			return "enemy_base"
		"X":
			return "extraction"
		"D":
			return "drop_zone"
		"E":
			return "enemy_spawn"
		"W":
			return "boss_spawn"
		_:
			return "floor"


static func get_elevation(map_data: Dictionary, pos: Vector2i) -> int:
	if not is_inside(pos):
		return 0
	var elev_rows: Array = map_data.get("elevation", [])
	if pos.y < elev_rows.size():
		var row_val: Variant = elev_rows[pos.y]
		if row_val is String:
			var row_str: String = row_val as String
			if pos.x < row_str.length():
				var ch: String = row_str.substr(pos.x, 1)
				match ch:
					"-", "v":
						return -1
					"0":
						return 0
					"1":
						return 1
					"2":
						return 2
					"3":
						return 3
					_:
						if ch.is_valid_int():
							return ch.to_int()
		elif row_val is Array:
			var row_arr: Array = row_val as Array
			if pos.x < row_arr.size():
				return int(row_arr[pos.x])
	return 0


static func is_walkable(map_data: Dictionary, tile_overrides: Dictionary, pos: Vector2i) -> bool:
	if not is_inside(pos):
		return false
	var kind: String = get_tile_kind(map_data, tile_overrides, pos)
	if kind == "wall" or kind == "chasm" or kind == "pillar" or kind == "enemy_base":
		return false
	return true


static func can_step_elevation(map_data: Dictionary, from_pos: Vector2i, to_pos: Vector2i) -> bool:
	var elev_a: int = get_elevation(map_data, from_pos)
	var elev_b: int = get_elevation(map_data, to_pos)
	return absi(elev_a - elev_b) <= 1


static func find_path(
	map_data: Dictionary,
	tile_overrides: Dictionary,
	start: Vector2i,
	goal: Vector2i,
	blocked: Dictionary,
	max_steps: int = 64
) -> Array[Vector2i]:
	var empty: Array[Vector2i] = []
	if not is_inside(start) or not is_inside(goal):
		return empty
	if start == goal:
		return [start]
	if not is_walkable(map_data, tile_overrides, goal):
		return empty
	if blocked.has(goal):
		return empty

	var open_list: Array[Vector2i] = [start]
	var in_open: Dictionary = {start: true}
	var came_from: Dictionary = {}
	var g_score: Dictionary = {start: 0.0}
	var f_score: Dictionary = {start: float(manhattan(start, goal))}
	var closed: Dictionary = {}

	while not open_list.is_empty():
		var best_idx: int = 0
		var best_f: float = float(f_score.get(open_list[0], 1e9))
		for i: int in range(1, open_list.size()):
			var candidate: Vector2i = open_list[i]
			var cf: float = float(f_score.get(candidate, 1e9))
			if cf < best_f:
				best_f = cf
				best_idx = i

		var current: Vector2i = open_list[best_idx]
		open_list.remove_at(best_idx)
		in_open.erase(current)

		if current == goal:
			return _reconstruct_path(came_from, current)

		closed[current] = true
		var cur_g: float = float(g_score.get(current, 1e9))
		if cur_g > float(max_steps):
			continue

		for d: Vector2i in DIRS_4:
			var next_pos: Vector2i = current + d
			if not is_inside(next_pos) or closed.has(next_pos):
				continue
			if not is_walkable(map_data, tile_overrides, next_pos):
				continue
			if not can_step_elevation(map_data, current, next_pos):
				continue
			if blocked.has(next_pos) and next_pos != goal:
				continue

			var step_cost: float = 1.0
			var tentative_g: float = cur_g + step_cost
			if tentative_g <= float(max_steps) and tentative_g < float(g_score.get(next_pos, 1e9)):
				came_from[next_pos] = current
				g_score[next_pos] = tentative_g
				var elev_bias: float = float(absi(get_elevation(map_data, next_pos) - get_elevation(map_data, goal))) * 0.01
				f_score[next_pos] = tentative_g + float(manhattan(next_pos, goal)) + elev_bias
				if not in_open.has(next_pos):
					open_list.append(next_pos)
					in_open[next_pos] = true

	return empty


static func _reconstruct_path(came_from: Dictionary, current: Vector2i) -> Array[Vector2i]:
	var path: Array[Vector2i] = [current]
	var cur: Vector2i = current
	while came_from.has(cur):
		cur = came_from[cur]
		path.push_front(cur)
	return path


static func get_reachable_tiles(
	map_data: Dictionary,
	tile_overrides: Dictionary,
	start: Vector2i,
	move_range: int,
	blocked: Dictionary
) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	if not is_inside(start) or move_range < 0:
		return result

	var visited: Dictionary = {start: 0}
	var queue: Array[Vector2i] = [start]
	var head: int = 0

	while head < queue.size():
		var cur: Vector2i = queue[head]
		head += 1
		var cur_dist: int = int(visited[cur])
		if cur_dist >= move_range:
			continue

		for d: Vector2i in DIRS_4:
			var next_pos: Vector2i = cur + d
			if not is_inside(next_pos):
				continue
			if not is_walkable(map_data, tile_overrides, next_pos):
				continue
			if not can_step_elevation(map_data, cur, next_pos):
				continue
			if blocked.has(next_pos):
				continue

			var next_dist: int = cur_dist + 1
			if next_dist <= move_range and (not visited.has(next_pos) or next_dist < int(visited[next_pos])):
				visited[next_pos] = next_dist
				queue.append(next_pos)

	for pos_var: Variant in visited.keys():
		var p: Vector2i = pos_var as Vector2i
		if p != start:
			result.append(p)
	return result


static func has_line_of_sight(
	map_data: Dictionary,
	tile_overrides: Dictionary,
	from_pos: Vector2i,
	to_pos: Vector2i
) -> bool:
	if not is_inside(from_pos) or not is_inside(to_pos):
		return false
	if from_pos == to_pos:
		return true

	var max_end_elev: int = maxi(get_elevation(map_data, from_pos), get_elevation(map_data, to_pos))

	# Bresenham line stepping
	var x0: int = from_pos.x
	var y0: int = from_pos.y
	var x1: int = to_pos.x
	var y1: int = to_pos.y

	var dx: int = absi(x1 - x0)
	var dy: int = -absi(y1 - y0)
	var sx: int = 1 if x0 < x1 else -1
	var sy: int = 1 if y0 < y1 else -1
	var err: int = dx + dy

	while true:
		if x0 == x1 and y0 == y1:
			break
		var e2: int = 2 * err
		if e2 >= dy:
			err += dy
			x0 += sx
		if e2 <= dx:
			err += dx
			y0 += sy
		var mid: Vector2i = Vector2i(x0, y0)
		if mid == to_pos:
			break
		var kind: String = get_tile_kind(map_data, tile_overrides, mid)
		if kind == "wall" or kind == "enemy_base" or kind == "pillar":
			return false
		var mid_elev: int = get_elevation(map_data, mid)
		if mid_elev > max_end_elev:
			return false

	return true


static func is_in_smoke(smoke_tiles: Array, pos: Vector2i) -> bool:
	for entry_var: Variant in smoke_tiles:
		if entry_var is Dictionary:
			var entry: Dictionary = entry_var as Dictionary
			if entry.get("pos", Vector2i(-99, -99)) == pos and int(entry.get("turns", 1)) > 0:
				return true
		elif entry_var is Vector2i:
			if (entry_var as Vector2i) == pos:
				return true
	return false


static func _is_cover_object(map_data: Dictionary, tile_overrides: Dictionary, drop_pods: Array, pos: Vector2i) -> bool:
	if not is_inside(pos):
		return false
	if drop_pods.has(pos):
		return true
	var kind: String = get_tile_kind(map_data, tile_overrides, pos)
	return kind == "cover" or kind == "pillar" or kind == "wall" or kind == "enemy_base"


static func has_directional_cover(
	map_data: Dictionary,
	tile_overrides: Dictionary,
	drop_pods: Array,
	smoke_tiles: Array,
	target: Vector2i,
	attacker: Vector2i
) -> bool:
	if is_in_smoke(smoke_tiles, target):
		return true
	var dist: int = manhattan(target, attacker)
	if dist <= 1:
		return false

	var diff: Vector2i = attacker - target
	# Check adjacent cardinal blockers facing the attacker direction
	for d: Vector2i in DIRS_4:
		var dot: int = diff.x * d.x + diff.y * d.y
		if dot > 0:
			var adj: Vector2i = target + d
			if _is_cover_object(map_data, tile_overrides, drop_pods, adj):
				return true

	# Standing directly on a cover tile grants low cover against distant non-flanked fire
	var target_kind: String = get_tile_kind(map_data, tile_overrides, target)
	if target_kind == "cover" or drop_pods.has(target):
		return true

	return false


static func get_aoe_tiles(
	map_data: Dictionary,
	origin: Vector2i,
	center: Vector2i,
	shape: String
) -> Array[Vector2i]:
	var tiles: Array[Vector2i] = []
	var _unused: Dictionary = map_data
	match shape:
		"single":
			if is_inside(center):
				tiles.append(center)
		"radius1":
			for dy: int in range(-1, 2):
				for dx: int in range(-1, 2):
					var p: Vector2i = center + Vector2i(dx, dy)
					if is_inside(p) and absi(dx) + absi(dy) <= 2:
						tiles.append(p)
		"radius3":
			for dy: int in range(-3, 4):
				for dx: int in range(-3, 4):
					var p: Vector2i = center + Vector2i(dx, dy)
					if is_inside(p) and manhattan(center, p) <= 3:
						tiles.append(p)
		"ring1":
			for dy: int in range(-1, 2):
				for dx: int in range(-1, 2):
					if dx == 0 and dy == 0:
						continue
					var p: Vector2i = center + Vector2i(dx, dy)
					if is_inside(p):
						tiles.append(p)
		"cross3":
			if is_inside(center):
				tiles.append(center)
			for d: Vector2i in DIRS_4:
				for step: int in range(1, 3):
					var p: Vector2i = center + d * step
					if is_inside(p):
						tiles.append(p)
		"line3":
			var delta: Vector2i = center - origin
			var step_dir: Vector2i = Vector2i(1, 0)
			if absi(delta.x) >= absi(delta.y):
				step_dir = Vector2i(1 if delta.x >= 0 else -1, 0)
			else:
				step_dir = Vector2i(0, 1 if delta.y >= 0 else -1)
			for i: int in range(-1, 2):
				var p: Vector2i = center + step_dir * i
				if is_inside(p) and not tiles.has(p):
					tiles.append(p)
		_:
			if is_inside(center):
				tiles.append(center)
	return tiles


static func compute_threat_map(
	reachable: Array[Vector2i],
	enemies: Array,
	map_data: Dictionary,
	tile_overrides: Dictionary,
	drop_pods: Array,
	smoke_tiles: Array
) -> Dictionary:
	var threat: Dictionary = {}
	for tile: Vector2i in reachable:
		var exposed_count: int = 0
		var covered_threat: bool = false
		var tile_elev: int = get_elevation(map_data, tile)

		for e_var: Variant in enemies:
			if not (e_var is Dictionary):
				continue
			var enemy: Dictionary = e_var as Dictionary
			if not bool(enemy.get("alive", true)) or int(enemy.get("hp", 0)) <= 0:
				continue
			var is_engaged: bool = bool(enemy.get("engaged", true))
			var e_pos: Vector2i = enemy.get("pos", Vector2i(-99, -99))
			var e_elev: int = get_elevation(map_data, e_pos)
			var e_range: int = int(enemy.get("weapon_range", 4))
			if e_elev > tile_elev:
				e_range += 1
			var dist: int = manhattan(e_pos, tile)
			var move_threat: int = mini(2, int(enemy.get("move_range", 3)))
			if dist <= e_range and has_line_of_sight(map_data, tile_overrides, e_pos, tile):
				if has_directional_cover(map_data, tile_overrides, drop_pods, smoke_tiles, tile, e_pos):
					covered_threat = true
				elif is_engaged:
					exposed_count += 1
				else:
					covered_threat = true
			elif is_engaged and dist <= e_range + move_threat and has_line_of_sight(map_data, tile_overrides, e_pos, tile):
				covered_threat = true

		if exposed_count > 0:
			threat[tile] = "danger"
		elif covered_threat:
			threat[tile] = "cover"
		else:
			threat[tile] = "safe"

	return threat
