class_name SectorMap3D
extends Node3D

const PLANET_DEFS: Array[Dictionary] = [
	{"pos": Vector3(-3.30, -1.70, 0.0), "radius": 0.88, "biome": 0, "tilt": Vector3(0.18, 0.0, -0.14), "has_ring": false, "ring_col": Color(1.0, 0.44, 0.16)},
	{"pos": Vector3(-1.05, 1.32, -0.35), "radius": 0.82, "biome": 1, "tilt": Vector3(-0.14, 0.0, 0.20), "has_ring": true, "ring_col": Color(0.28, 0.96, 0.46), "ring_tilt": Vector3(68.0, 22.0, -18.0), "ring_inner": 1.05, "ring_outer": 1.24, "ring_alpha": 0.30},
	{"pos": Vector3(1.22, -1.10, -0.20), "radius": 0.86, "biome": 2, "tilt": Vector3(0.22, 0.0, -0.22), "has_ring": true, "ring_col": Color(0.96, 0.80, 0.36), "ring_tilt": Vector3(64.0, -18.0, 16.0), "ring_inner": 1.12, "ring_outer": 1.48, "ring_alpha": 0.46},
	{"pos": Vector3(3.25, 1.62, -0.45), "radius": 0.84, "biome": 3, "tilt": Vector3(-0.20, 0.0, 0.16), "has_ring": true, "ring_col": Color(0.84, 0.30, 1.0), "ring_tilt": Vector3(72.0, 28.0, -24.0), "ring_inner": 1.08, "ring_outer": 1.42, "ring_alpha": 0.42}
]

var _cam: Camera3D = null
var _planet_pivots: Array[Node3D] = []
var _planet_mats: Array[ShaderMaterial] = []
var _ring_mats: Array[StandardMaterial3D] = []
var _cruiser_pivot: Node3D = null
var _selected_idx: int = 0
var _t: float = 0.0


func _ready() -> void:
	_build_environment()
	_build_planets()
	_build_strike_cruiser()


func _build_environment() -> void:
	var env: Environment = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.010, 0.020, 0.032, 0.0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.14, 0.22, 0.30)
	env.ambient_light_energy = 0.26
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.38
	env.glow_hdr_threshold = 1.38
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	add_child(we)

	_cam = Camera3D.new()
	_cam.fov = 38.0
	add_child(_cam)
	_cam.look_at_from_position(Vector3(0.0, 0.45, 12.2), Vector3(0.0, 0.0, 0.0), Vector3.UP)

	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.92, 0.80)
	sun.light_energy = 1.25
	sun.rotation_degrees = Vector3(-20.0, -56.0, 0.0)
	add_child(sun)

	var fill: OmniLight3D = OmniLight3D.new()
	fill.light_color = Color(0.24, 0.72, 1.0)
	fill.light_energy = 0.55
	fill.omni_range = 24.0
	fill.position = Vector3(-6.0, 2.5, 6.5)
	add_child(fill)


func _build_planets() -> void:
	var sh: Shader = load("res://shaders/planet_surface.gdshader") as Shader
	for i: int in range(PLANET_DEFS.size()):
		var cfg: Dictionary = PLANET_DEFS[i]
		var holder: Node3D = Node3D.new()
		holder.position = cfg["pos"] as Vector3
		holder.rotation = cfg["tilt"] as Vector3
		add_child(holder)

		var spin_pivot: Node3D = Node3D.new()
		holder.add_child(spin_pivot)
		_planet_pivots.append(spin_pivot)

		var sphere: MeshInstance3D = MeshInstance3D.new()
		var sm: SphereMesh = SphereMesh.new()
		sm.radius = float(cfg["radius"])
		sm.height = float(cfg["radius"]) * 2.0
		sm.radial_segments = 48
		sm.rings = 32
		sphere.mesh = sm
		var pmat: ShaderMaterial = ShaderMaterial.new()
		pmat.shader = sh
		pmat.set_shader_parameter("biome_type", int(cfg["biome"]))
		pmat.set_shader_parameter("rot_speed", 0.09 + float(i) * 0.018)
		pmat.set_shader_parameter("unlocked_mix", 1.0 if i == 0 else 0.72)
		pmat.set_shader_parameter("selected_boost", 1.0 if i == 0 else 0.0)
		sphere.material_override = pmat
		spin_pivot.add_child(sphere)
		_planet_mats.append(pmat)

		# Translucent spore-cloud halo for Hive Catacombs
		if int(cfg["biome"]) == 1:
			var cloud: MeshInstance3D = MeshInstance3D.new()
			var csm: SphereMesh = SphereMesh.new()
			csm.radius = float(cfg["radius"]) * 1.07
			csm.height = csm.radius * 2.0
			csm.radial_segments = 32
			csm.rings = 20
			cloud.mesh = csm
			var cmat: StandardMaterial3D = StandardMaterial3D.new()
			cmat.albedo_color = Color(0.28, 0.94, 0.44, 0.14)
			cmat.emission_enabled = true
			cmat.emission = Color(0.24, 0.92, 0.42)
			cmat.emission_energy_multiplier = 0.65
			cmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			cmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			cmat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
			cloud.material_override = cmat
			spin_pivot.add_child(cloud)

		var r_mat_ref: StandardMaterial3D = null
		if bool(cfg.get("has_ring", false)):
			var ring: MeshInstance3D = MeshInstance3D.new()
			var tor: TorusMesh = TorusMesh.new()
			var r_in: float = float(cfg.get("ring_inner", 1.1))
			var r_out: float = float(cfg.get("ring_outer", 1.4))
			tor.inner_radius = r_in
			tor.outer_radius = r_out
			tor.rings = 56
			tor.ring_segments = 8
			ring.mesh = tor
			ring.scale = Vector3(1.0, 0.08, 1.0)
			ring.rotation_degrees = cfg.get("ring_tilt", Vector3(68.0, 15.0, 0.0)) as Vector3
			var rcol: Color = cfg["ring_col"] as Color
			var rmat: StandardMaterial3D = StandardMaterial3D.new()
			rmat.albedo_color = Color(rcol.r, rcol.g, rcol.b, float(cfg.get("ring_alpha", 0.36)))
			rmat.emission_enabled = true
			rmat.emission = rcol
			rmat.emission_energy_multiplier = 1.15
			rmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			rmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			ring.material_override = rmat
			holder.add_child(ring)
			r_mat_ref = rmat
		_ring_mats.append(r_mat_ref)


func _build_strike_cruiser() -> void:
	_cruiser_pivot = Node3D.new()
	add_child(_cruiser_pivot)
	var hull: MeshInstance3D = MeshInstance3D.new()
	var bm: BoxMesh = BoxMesh.new()
	bm.size = Vector3(0.14, 0.09, 0.44)
	hull.mesh = bm
	var hmat: StandardMaterial3D = StandardMaterial3D.new()
	hmat.albedo_color = Color(0.18, 0.34, 0.24)
	hmat.metallic = 0.65
	hmat.roughness = 0.35
	hull.material_override = hmat
	_cruiser_pivot.add_child(hull)

	var prow: MeshInstance3D = MeshInstance3D.new()
	var pm: PrismMesh = PrismMesh.new()
	pm.size = Vector3(0.18, 0.16, 0.14)
	prow.mesh = pm
	prow.material_override = hmat
	prow.rotation_degrees = Vector3(90.0, 0.0, 0.0)
	prow.position = Vector3(0.0, 0.0, 0.27)
	_cruiser_pivot.add_child(prow)

	var eng: MeshInstance3D = MeshInstance3D.new()
	var em: SphereMesh = SphereMesh.new()
	em.radius = 0.055
	em.height = 0.11
	eng.mesh = em
	var emat: StandardMaterial3D = StandardMaterial3D.new()
	emat.albedo_color = Color(0.36, 0.96, 1.0)
	emat.emission_enabled = true
	emat.emission = Color(0.36, 0.96, 1.0)
	emat.emission_energy_multiplier = 3.2
	emat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	eng.material_override = emat
	eng.position = Vector3(0.0, 0.0, -0.24)
	_cruiser_pivot.add_child(eng)


func set_state(selected_idx: int, unlocked_flags: Array[bool]) -> void:
	_selected_idx = clampi(selected_idx, 0, PLANET_DEFS.size() - 1)
	for i: int in range(_planet_mats.size()):
		var unl: bool = unlocked_flags[i] if i < unlocked_flags.size() else (i == 0)
		var sel: bool = (i == _selected_idx)
		_planet_mats[i].set_shader_parameter("unlocked_mix", 1.0 if (unl or sel) else 0.72)
		_planet_mats[i].set_shader_parameter("selected_boost", 1.0 if sel else 0.0)
		if i < _ring_mats.size() and _ring_mats[i] != null:
			var base_a: float = float(PLANET_DEFS[i].get("ring_alpha", 0.36))
			_ring_mats[i].albedo_color.a = minf(0.85, base_a * (1.45 if sel else (1.0 if unl else 0.65)))


func get_planet_screen_pos(idx: int) -> Vector2:
	if _cam == null or idx < 0 or idx >= PLANET_DEFS.size():
		return Vector2(-999.0, -999.0)
	var wp: Vector3 = PLANET_DEFS[idx]["pos"] as Vector3
	return _cam.unproject_position(wp)


func get_planet_screen_radius(idx: int, vp_height: float) -> float:
	if _cam == null or idx < 0 or idx >= PLANET_DEFS.size():
		return 34.0
	var wp: Vector3 = PLANET_DEFS[idx]["pos"] as Vector3
	var r: float = float(PLANET_DEFS[idx]["radius"])
	var c_sp: Vector2 = _cam.unproject_position(wp)
	var e_sp: Vector2 = _cam.unproject_position(wp + Vector3(r, 0.0, 0.0))
	return clampf(c_sp.distance_to(e_sp), 24.0, vp_height * 0.16)


func _process(dt: float) -> void:
	_t += dt
	if _cam != null:
		var vp: Viewport = get_viewport()
		if vp != null:
			var vs: Vector2 = vp.get_visible_rect().size
			if vs.x > 10.0 and vs.y > 10.0:
				var aspect: float = vs.x / vs.y
				var target_z: float = clampf(12.2 * maxf(1.0, 1.24 / aspect), 12.2, 19.5)
				if absf(_cam.position.z - target_z) > 0.05:
					_cam.look_at_from_position(Vector3(0.0, 0.45, target_z), Vector3(0.0, 0.0, 0.0), Vector3.UP)
	for i: int in range(_planet_pivots.size()):
		var p_node: Node3D = _planet_pivots[i]
		p_node.rotation.y += dt * (0.14 if i == _selected_idx else 0.07)
	if _cruiser_pivot != null and _selected_idx >= 0 and _selected_idx < PLANET_DEFS.size():
		var cfg: Dictionary = PLANET_DEFS[_selected_idx]
		var center: Vector3 = cfg["pos"] as Vector3
		var orbit_r: float = float(cfg["radius"]) + 0.42
		var ang: float = _t * 0.92
		var ship_pos: Vector3 = center + Vector3(cos(ang) * orbit_r, sin(ang * 1.4) * 0.18 + 0.14, sin(ang) * orbit_r)
		var next_pos: Vector3 = center + Vector3(cos(ang + 0.05) * orbit_r, sin((ang + 0.05) * 1.4) * 0.18 + 0.14, sin(ang + 0.05) * orbit_r)
		_cruiser_pivot.position = ship_pos
		_cruiser_pivot.look_at(next_pos, Vector3.UP)
