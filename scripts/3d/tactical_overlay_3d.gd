class_name TacticalOverlay3D
extends Node3D

var _tile_shader: Shader = null
var _beam_shader: Shader = null
var _perimeter_shader: Shader = null

var _tiles_root: Node3D = null
var _path_root: Node3D = null
var _intents_root: Node3D = null
var _shields_root: Node3D = null

var _quad_mesh: PlaneMesh = null
var _bead_mesh: SphereMesh = null
var _shield_mesh: TorusMesh = null
var _arc_seg_mesh: CylinderMesh = null
var _path_seg_mesh: CylinderMesh = null
var _intent_ring_mesh: TorusMesh = null
var _ribbon_cache: Dictionary = {}


func _ready() -> void:
	if ResourceLoader.exists("res://shaders/tactical_tile.gdshader"):
		_tile_shader = load("res://shaders/tactical_tile.gdshader") as Shader
	if ResourceLoader.exists("res://shaders/energy_beam.gdshader"):
		_beam_shader = load("res://shaders/energy_beam.gdshader") as Shader
	if ResourceLoader.exists("res://shaders/perimeter_line.gdshader"):
		_perimeter_shader = load("res://shaders/perimeter_line.gdshader") as Shader

	_tiles_root = Node3D.new()
	_path_root = Node3D.new()
	_intents_root = Node3D.new()
	_shields_root = Node3D.new()
	add_child(_tiles_root)
	add_child(_path_root)
	add_child(_intents_root)
	add_child(_shields_root)

	_quad_mesh = PlaneMesh.new()
	_quad_mesh.size = Vector2(GameData.TILE_SIZE_3D * 0.94, GameData.TILE_SIZE_3D * 0.94)

	_bead_mesh = SphereMesh.new()
	_bead_mesh.radius = 0.068
	_bead_mesh.height = 0.136
	_bead_mesh.radial_segments = 10
	_bead_mesh.rings = 6

	_shield_mesh = TorusMesh.new()
	_shield_mesh.inner_radius = 0.66
	_shield_mesh.outer_radius = 0.74
	_shield_mesh.rings = 32
	_shield_mesh.ring_segments = 8

	_arc_seg_mesh = CylinderMesh.new()
	_arc_seg_mesh.top_radius = 0.028
	_arc_seg_mesh.bottom_radius = 0.028
	_arc_seg_mesh.height = 1.0
	_arc_seg_mesh.radial_segments = 8

	_path_seg_mesh = CylinderMesh.new()
	_path_seg_mesh.top_radius = 0.036
	_path_seg_mesh.bottom_radius = 0.036
	_path_seg_mesh.height = 1.0
	_path_seg_mesh.radial_segments = 8

	_intent_ring_mesh = TorusMesh.new()
	_intent_ring_mesh.inner_radius = 0.84
	_intent_ring_mesh.outer_radius = 0.90
	_intent_ring_mesh.rings = 32
	_intent_ring_mesh.ring_segments = 8


func _clear_children(node: Node3D) -> void:
	if node == null:
		return
	for c: Node in node.get_children():
		c.queue_free()


func _get_ribbon_mesh(length: float, width: float) -> PlaneMesh:
	var key: String = "%.2f_%.2f" % [length, width]
	if _ribbon_cache.has(key):
		return _ribbon_cache[key] as PlaneMesh
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(length, width)
	_ribbon_cache[key] = pm
	return pm


func _make_perimeter_mat(color: Color, energy: float = 1.75, flow_spd: float = 1.4, dash_freq: float = 2.0, dash_str: float = 0.22) -> Material:
	if _perimeter_shader != null:
		var sm: ShaderMaterial = ShaderMaterial.new()
		sm.shader = _perimeter_shader
		sm.set_shader_parameter("line_color", color)
		sm.set_shader_parameter("emission_boost", energy)
		sm.set_shader_parameter("flow_speed", flow_spd)
		sm.set_shader_parameter("dash_freq", dash_freq)
		sm.set_shader_parameter("dash_strength", dash_str)
		return sm
	var fb: StandardMaterial3D = StandardMaterial3D.new()
	fb.albedo_color = color
	fb.emission_enabled = true
	fb.emission = Color(color.r, color.g, color.b)
	fb.emission_energy_multiplier = energy
	fb.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	fb.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	return fb


func _make_tile_mat(color: Color, border_w: float = 0.08, pulse_spd: float = 3.0) -> Material:
	if _tile_shader != null:
		var sm: ShaderMaterial = ShaderMaterial.new()
		sm.shader = _tile_shader
		sm.set_shader_parameter("tint_color", color)
		sm.set_shader_parameter("border_width", border_w)
		sm.set_shader_parameter("pulse_speed", pulse_spd)
		sm.set_shader_parameter("scan_density", 10.0)
		return sm
	var fallback: StandardMaterial3D = StandardMaterial3D.new()
	fallback.albedo_color = color
	fallback.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	fallback.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	return fallback


func _spawn_tile_quad(pos: Vector2i, elev: int, color: Color, y_bias: float = 0.06, border_w: float = 0.085, pulse_spd: float = 3.2) -> void:
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = _quad_mesh
	mi.material_override = _make_tile_mat(color, border_w, pulse_spd)
	var wp: Vector3 = GameData.grid_to_world(pos, elev)
	mi.position = wp + Vector3(0.0, y_bias, 0.0)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_tiles_root.add_child(mi)


func _build_perimeter_contour(
	tiles: Array[Vector2i],
	map_data: Dictionary,
	color: Color,
	y_bias: float = 0.06,
	width: float = 0.115,
	energy: float = 1.85,
	dash_str: float = 0.22
) -> void:
	if tiles.is_empty():
		return
	var in_set: Dictionary = {}
	for t: Vector2i in tiles:
		in_set[t] = true

	var ts: float = GameData.TILE_SIZE_3D
	var half: float = ts * 0.5
	var ribbon_mesh: PlaneMesh = _get_ribbon_mesh(ts + width * 0.85, width)
	var mat: Material = _make_perimeter_mat(color, energy, 1.35, 2.0, dash_str)

	var edges: Array[Dictionary] = [
		{"d": Vector2i(0, -1), "off": Vector3(0.0, 0.0, -half), "rot": 0.0},
		{"d": Vector2i(0, 1), "off": Vector3(0.0, 0.0, half), "rot": 0.0},
		{"d": Vector2i(-1, 0), "off": Vector3(-half, 0.0, 0.0), "rot": PI * 0.5},
		{"d": Vector2i(1, 0), "off": Vector3(half, 0.0, 0.0), "rot": PI * 0.5}
	]

	for p: Vector2i in tiles:
		var elev: int = TacticalPathfinder.get_elevation(map_data, p)
		var wp: Vector3 = GameData.grid_to_world(p, elev)
		for e: Dictionary in edges:
			var nb: Vector2i = p + (e["d"] as Vector2i)
			if not in_set.has(nb):
				var mi: MeshInstance3D = MeshInstance3D.new()
				mi.mesh = ribbon_mesh
				mi.material_override = mat
				mi.position = wp + (e["off"] as Vector3) + Vector3(0.0, y_bias, 0.0)
				mi.rotation.y = float(e["rot"])
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				_tiles_root.add_child(mi)


func _build_tile_frame(pos: Vector2i, elev: int, color: Color, y_bias: float = 0.08, width: float = 0.09, energy: float = 1.85, rot_deg: float = 0.0, scale_f: float = 0.90) -> void:
	var ts: float = GameData.TILE_SIZE_3D * scale_f
	var half: float = ts * 0.5
	var ribbon_mesh: PlaneMesh = _get_ribbon_mesh(ts + width * 0.85, width)
	var mat: Material = _make_perimeter_mat(color, energy, 2.2, 1.0, 0.08)

	var holder: Node3D = Node3D.new()
	holder.position = GameData.grid_to_world(pos, elev) + Vector3(0.0, y_bias, 0.0)
	holder.rotation_degrees = Vector3(0.0, rot_deg, 0.0)
	_tiles_root.add_child(holder)

	var offsets: Array[Vector3] = [
		Vector3(0.0, 0.0, -half),
		Vector3(0.0, 0.0, half),
		Vector3(-half, 0.0, 0.0),
		Vector3(half, 0.0, 0.0)
	]
	var rots: Array[float] = [0.0, 0.0, PI * 0.5, PI * 0.5]
	for i: int in range(4):
		var mi: MeshInstance3D = MeshInstance3D.new()
		mi.mesh = ribbon_mesh
		mi.material_override = mat
		mi.position = offsets[i]
		mi.rotation.y = rots[i]
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		holder.add_child(mi)


func refresh(engine: BattleEngine) -> void:
	_clear_children(_tiles_root)
	_clear_children(_path_root)
	_clear_children(_intents_root)
	_clear_children(_shields_root)

	if engine == null or engine.map_data.is_empty():
		return

	var show_grid: bool = true
	var show_threat: bool = true
	var show_intents: bool = true
	var cm: Node = get_node_or_null("/root/CampaignManager")
	if cm != null:
		var st: Dictionary = cm.get("settings") as Dictionary
		show_grid = bool(st.get("show_grid", true))
		show_threat = bool(st.get("show_threat", true))
		show_intents = bool(st.get("show_intents", true))

	# 1. Reachable move tiles: Chaos Gate glowing perimeter contour ONLY (keeps floor clean!)
	if show_grid and engine.phase == "squad":
		var mode: String = engine.action_mode
		if mode == "move":
			var reach: Array[Vector2i] = engine.get_reachable_tiles()
			_build_perimeter_contour(reach, engine.map_data, Color(0.28, 0.92, 1.0, 0.94), 0.056, 0.125, 1.9, 0.18)
			if show_threat:
				var threat_map: Dictionary = engine.get_threat_map()
				var danger_tiles: Array[Vector2i] = []
				for p: Vector2i in reach:
					if str(threat_map.get(p, "safe")) == "danger":
						danger_tiles.append(p)
						_spawn_tile_quad(p, engine.get_tile_elevation(p), Color(0.98, 0.24, 0.20, 0.11), 0.044, 0.04, 2.2)

		# 2. Attackable / skill / tactical gadget target frames
		var attackables: Array[Vector2i] = engine.get_attackable_tiles()
		for tp: Vector2i in attackables:
			var elev_t: int = engine.get_tile_elevation(tp)
			var col_t: Color = Color(1.0, 0.26, 0.22, 0.92)
			var y_t: float = 0.082
			if mode == "skill":
				var sk: Dictionary = engine.get_selected_skill()
				col_t = sk.get("color", Color(0.28, 0.92, 1.0)) as Color
				col_t.a = 0.92
			elif mode == "plant_bomb":
				col_t = Color(1.0, 0.56, 0.16, 0.94)
				y_t = 0.084
			elif mode == "deploy_beacon":
				col_t = Color(0.32, 0.92, 1.0, 0.94)
				y_t = 0.084
			var is_struct_t: bool = engine.active_bases.has(tp)
			if not is_struct_t:
				for obj_t: Dictionary in engine.objectives:
					if not bool(obj_t.get("completed", false)) and str(obj_t.get("type", "")) == "destroy_structure" and obj_t.get("pos", Vector2i(-99, -99)) == tp:
						is_struct_t = true
						break
			if is_struct_t:
				_build_tile_frame(tp, elev_t, col_t, 0.10, 0.135, 2.45, 0.0, 1.18)
				_build_tile_frame(tp, elev_t, Color(1.0, 0.82, 0.24, 0.94), 1.55, 0.085, 2.35, 45.0, 1.02)
			else:
				_build_tile_frame(tp, elev_t, col_t, y_t, 0.095, 1.95, 0.0, 0.88)

		# 3. Deployable Reserve Drop Zones
		if mode == "deploy_reserve":
			var drop_tiles: Array[Vector2i] = engine.get_deployable_drop_tiles()
			_build_perimeter_contour(drop_tiles, engine.map_data, Color(0.28, 0.92, 1.0, 0.96), 0.09, 0.13, 2.2, 0.14)
			for dp: Vector2i in drop_tiles:
				_spawn_tile_quad(dp, engine.get_tile_elevation(dp), Color(0.22, 0.88, 1.0, 0.18), 0.055, 0.08, 4.0)

		# 4. Hover Destination Diamond Cursor + Path Spline / Targeting Sightline / AoE preview
		var hov: Vector2i = engine.hovered_tile
		if TacticalPathfinder.is_inside(hov):
			var elev_h: int = engine.get_tile_elevation(hov)
			var hov_attackable: bool = attackables.has(hov)
			var cursor_col: Color = Color(0.46, 0.96, 1.0, 0.98) if (mode == "move" and not hov_attackable) else Color(1.0, 0.88, 0.28, 0.96)
			_build_tile_frame(hov, elev_h, cursor_col, 0.115, 0.11, 2.4, 45.0, 0.58)
			_build_tile_frame(hov, elev_h, cursor_col, 0.105, 0.075, 1.85, 0.0, 0.90)
			if hov_attackable:
				var sel_hero: Dictionary = engine.get_selected_hero()
				if not sel_hero.is_empty():
					var h_pos: Vector2i = sel_hero.get("pos", Vector2i(-1, -1)) as Vector2i
					if TacticalPathfinder.is_inside(h_pos) and h_pos != hov:
						var p_start: Vector3 = GameData.grid_to_world(h_pos, engine.get_tile_elevation(h_pos)) + Vector3(0.0, 1.25, 0.0)
						var p_end: Vector3 = GameData.grid_to_world(hov, elev_h) + Vector3(0.0, 1.35, 0.0)
						_build_sightline(p_start, p_end, Color(1.0, 0.42, 0.20, 0.92))
			if mode == "skill":
				var aoe: Array[Vector2i] = engine.get_preview_aoe(hov)
				var sk_h: Dictionary = engine.get_selected_skill()
				var aoe_col: Color = sk_h.get("color", Color(1.0, 0.82, 0.30)) as Color
				aoe_col.a = 0.26
				for ap: Vector2i in aoe:
					if ap != hov:
						_spawn_tile_quad(ap, engine.get_tile_elevation(ap), aoe_col, 0.068, 0.08, 4.4)
			elif mode == "move" and not hov_attackable:
				var path: Array[Vector2i] = engine.get_preview_path(hov)
				_build_path_spline(path, engine.map_data)

	# 5. Locked Boss Charged Slam Warning Tiles (always visible for survival clarity!)
	var locked_slam_tiles: Dictionary = {}
	var slam_list: Array[Vector2i] = []
	for e: Dictionary in engine.enemies:
		if not bool(e.get("alive", false)):
			continue
		var slam_arr: Variant = e.get("charged_slam_tiles", [])
		if slam_arr is Array:
			for sv: Variant in slam_arr as Array:
				if sv is Vector2i:
					var sp_tile: Vector2i = sv as Vector2i
					if TacticalPathfinder.is_inside(sp_tile) and not locked_slam_tiles.has(sp_tile):
						locked_slam_tiles[sp_tile] = true
						slam_list.append(sp_tile)
						_spawn_tile_quad(sp_tile, engine.get_tile_elevation(sp_tile), Color(0.98, 0.14, 0.12, 0.26), 0.088, 0.10, 5.2)
	if not slam_list.is_empty():
		_build_perimeter_contour(slam_list, engine.map_data, Color(1.0, 0.22, 0.16, 0.96), 0.098, 0.14, 2.3, 0.10)

	# 6. Boss Slam Warning Tiles & Enemy Intent Laser Arcs (arcs stay hover-only!)
	if show_intents:
		_build_enemy_intents(engine, locked_slam_tiles)

	# 7. Directional Cover Shield Diamonds on shielded heroes
	_build_shield_indicators(engine)


func _build_sightline(p0: Vector3, p1: Vector3, color: Color) -> void:
	var seg_len: float = p0.distance_to(p1)
	if seg_len < 0.05:
		return
	var line_mat: StandardMaterial3D = StandardMaterial3D.new()
	line_mat.albedo_color = color
	line_mat.emission_enabled = true
	line_mat.emission = Color(color.r, color.g, color.b)
	line_mat.emission_energy_multiplier = 2.6
	line_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	line_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED

	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = _arc_seg_mesh
	mi.material_override = line_mat
	mi.position = (p0 + p1) * 0.5
	var dir: Vector3 = (p1 - p0).normalized()
	mi.basis = Basis.looking_at(dir, Vector3.UP if absf(dir.y) < 0.95 else Vector3.RIGHT)
	mi.rotate_object_local(Vector3.RIGHT, deg_to_rad(90.0))
	mi.scale = Vector3(1.15, seg_len, 1.15)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_path_root.add_child(mi)

	var orb: MeshInstance3D = MeshInstance3D.new()
	orb.mesh = _bead_mesh
	orb.material_override = line_mat
	orb.position = p1
	orb.scale = Vector3(1.65, 1.65, 1.65)
	orb.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_path_root.add_child(orb)


func _build_path_spline(path: Array[Vector2i], map_data: Dictionary) -> void:
	if path.size() <= 1:
		return
	var line_mat: StandardMaterial3D = StandardMaterial3D.new()
	line_mat.albedo_color = Color(0.46, 0.96, 1.0, 0.94)
	line_mat.emission_enabled = true
	line_mat.emission = Color(0.32, 0.92, 1.0)
	line_mat.emission_energy_multiplier = 2.4
	line_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	line_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED

	var pts: Array[Vector3] = []
	for i: int in range(path.size()):
		var p: Vector2i = path[i]
		pts.append(GameData.grid_to_world(p, TacticalPathfinder.get_elevation(map_data, p)) + Vector3(0.0, 0.24, 0.0))

	# Smooth corner bevel points at turns for Chaos Gate spline look
	var smooth_pts: Array[Vector3] = [pts[0]]
	for i: int in range(1, pts.size() - 1):
		var prev_p: Vector3 = pts[i - 1]
		var cur_p: Vector3 = pts[i]
		var next_p: Vector3 = pts[i + 1]
		var d1: Vector3 = (cur_p - prev_p).normalized()
		var d2: Vector3 = (next_p - cur_p).normalized()
		if d1.dot(d2) < 0.95:
			smooth_pts.append(cur_p - d1 * 0.42)
			smooth_pts.append(cur_p + d2 * 0.42)
		else:
			smooth_pts.append(cur_p)
	smooth_pts.append(pts[pts.size() - 1])

	for s: int in range(smooth_pts.size() - 1):
		var p0: Vector3 = smooth_pts[s]
		var p1: Vector3 = smooth_pts[s + 1]
		var seg_len: float = p0.distance_to(p1)
		if seg_len < 0.01:
			continue
		var mi: MeshInstance3D = MeshInstance3D.new()
		mi.mesh = _path_seg_mesh
		mi.material_override = line_mat
		mi.position = (p0 + p1) * 0.5
		var dir: Vector3 = (p1 - p0).normalized()
		mi.basis = Basis.looking_at(dir, Vector3.UP if absf(dir.y) < 0.95 else Vector3.RIGHT)
		mi.rotate_object_local(Vector3.RIGHT, deg_to_rad(90.0))
		mi.scale = Vector3(1.0, seg_len * 1.02, 1.0)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_path_root.add_child(mi)

	# Glowing node orbs at start and destination
	for end_pt: Vector3 in [pts[0], pts[pts.size() - 1]]:
		var orb: MeshInstance3D = MeshInstance3D.new()
		orb.mesh = _bead_mesh
		orb.material_override = line_mat
		orb.position = end_pt
		orb.scale = Vector3(1.35, 0.7, 1.35)
		orb.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_path_root.add_child(orb)


func _build_enemy_intents(engine: BattleEngine, locked_slam_tiles: Dictionary = {}) -> void:
	var hov: Vector2i = engine.hovered_tile
	var ring_mat: StandardMaterial3D = StandardMaterial3D.new()
	ring_mat.albedo_color = Color(0.92, 0.18, 0.16, 0.48)
	ring_mat.emission_enabled = true
	ring_mat.emission = Color(0.92, 0.16, 0.14)
	ring_mat.emission_energy_multiplier = 1.05
	ring_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ring_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED

	var boss_ring_mat: StandardMaterial3D = StandardMaterial3D.new()
	boss_ring_mat.albedo_color = Color(1.0, 0.24, 0.12, 0.62)
	boss_ring_mat.emission_enabled = true
	boss_ring_mat.emission = Color(1.0, 0.24, 0.12)
	boss_ring_mat.emission_energy_multiplier = 1.35
	boss_ring_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	boss_ring_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED

	for intent: Dictionary in engine.enemy_intents:
		var from_tile: Vector2i = intent.get("from", Vector2i.ZERO) as Vector2i
		var to_tile: Vector2i = intent.get("to", Vector2i.ZERO) as Vector2i
		var is_boss: bool = bool(intent.get("is_boss", false))
		var is_charged: bool = bool(intent.get("is_charged", false))
		var is_engaged: bool = bool(intent.get("is_engaged", false))
		var from_elev: int = engine.get_tile_elevation(from_tile)
		var from_w: Vector3 = GameData.grid_to_world(from_tile, from_elev)

		var is_hovered_enemy: bool = TacticalPathfinder.is_inside(hov) and hov == from_tile
		if is_engaged or is_charged or is_hovered_enemy:
			var r_mi: MeshInstance3D = MeshInstance3D.new()
			r_mi.mesh = _intent_ring_mesh
			r_mi.material_override = boss_ring_mat if (is_boss or is_charged) else ring_mat
			var r_scale: float = 1.32 if is_boss else 1.0
			r_mi.scale = Vector3(r_scale, 0.35, r_scale)
			r_mi.position = from_w + Vector3(0.0, 0.044, 0.0)
			r_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			_intents_root.add_child(r_mi)

		if is_boss and (is_charged or is_hovered_enemy):
			var tiles: Array = intent.get("tiles", [])
			for tv: Variant in tiles:
				var tp: Vector2i = tv as Vector2i
				if not locked_slam_tiles.has(tp):
					var tile_alpha: float = 0.28 if is_charged else 0.16
					_spawn_tile_quad(tp, engine.get_tile_elevation(tp), Color(0.96, 0.14, 0.12, tile_alpha), 0.082, 0.09, 4.6)

		var show_arc: bool = TacticalPathfinder.is_inside(hov) and (hov == from_tile or hov == to_tile) and (is_engaged or is_charged or is_hovered_enemy)
		if not show_arc:
			continue

		var col: Color = Color(0.96, 0.22, 0.16, 0.72) if not is_boss else Color(1.0, 0.26, 0.12, 0.82)
		var start_w: Vector3 = from_w + Vector3(0.0, 2.25 if is_boss else 1.50, 0.0)
		var end_w: Vector3 = GameData.grid_to_world(to_tile, engine.get_tile_elevation(to_tile)) + Vector3(0.0, 1.20, 0.0)

		var seg_mat: StandardMaterial3D = StandardMaterial3D.new()
		seg_mat.albedo_color = col
		seg_mat.emission_enabled = true
		seg_mat.emission = Color(col.r, col.g, col.b)
		seg_mat.emission_energy_multiplier = 1.45 if is_boss else 1.25
		seg_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		seg_mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
		seg_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED

		var segments: int = 16
		var arc_h: float = 2.05 if is_boss else 1.40
		for s: int in range(segments):
			var t0: float = float(s) / float(segments)
			var t1: float = float(s + 1) / float(segments)
			var p0: Vector3 = start_w.lerp(end_w, t0) + Vector3(0, sin(t0 * PI) * arc_h, 0)
			var p1: Vector3 = start_w.lerp(end_w, t1) + Vector3(0, sin(t1 * PI) * arc_h, 0)
			var mid: Vector3 = (p0 + p1) * 0.5
			var seg_len: float = p0.distance_to(p1)
			if seg_len < 0.01:
				continue
			var mi: MeshInstance3D = MeshInstance3D.new()
			mi.mesh = _arc_seg_mesh
			mi.material_override = seg_mat
			mi.position = mid
			var dir: Vector3 = (p1 - p0).normalized()
			mi.basis = Basis.looking_at(dir, Vector3.UP if absf(dir.y) < 0.95 else Vector3.RIGHT)
			mi.rotate_object_local(Vector3.RIGHT, deg_to_rad(90.0))
			var thickness: float = 1.20 if is_boss else 0.95
			mi.scale = Vector3(thickness, seg_len * 1.03, thickness)
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			_intents_root.add_child(mi)


func _build_shield_indicators(engine: BattleEngine) -> void:
	var shield_mat: StandardMaterial3D = StandardMaterial3D.new()
	shield_mat.albedo_color = Color(0.26, 0.92, 1.0, 0.72)
	shield_mat.emission_enabled = true
	shield_mat.emission = Color(0.26, 0.92, 1.0)
	shield_mat.emission_energy_multiplier = 2.0
	shield_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	shield_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED

	for sp: Vector2i in engine.get_shielded_heroes():
		var wp: Vector3 = GameData.grid_to_world(sp, engine.get_tile_elevation(sp))
		var sh: MeshInstance3D = MeshInstance3D.new()
		sh.mesh = _shield_mesh
		sh.material_override = shield_mat
		sh.position = wp + Vector3(0.0, 0.24, 0.0)
		sh.scale = Vector3(1.0, 0.45, 1.0)
		sh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_shields_root.add_child(sh)
