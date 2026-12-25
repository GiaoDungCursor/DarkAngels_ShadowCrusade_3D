class_name MenuDiorama3D
extends Node3D

var _cam_pivot: Node3D = null
var _camera: Camera3D = null
var _spin_sword: Node3D = null
var _flickers: Array[Dictionary] = []
var _time: float = 0.0


const SHRINE_CENTER: Vector3 = Vector3(1.9, 0.0, 0.0)


func _ready() -> void:
	_setup_env()
	_build_courtyard()
	_build_heroes_formation()
	_build_embers()

	_cam_pivot = Node3D.new()
	_cam_pivot.position = Vector3(0.15, 1.28, 0.0)
	add_child(_cam_pivot)

	_camera = Camera3D.new()
	_camera.fov = 38.0
	_camera.position = Vector3(0.0, 2.9, 9.8)
	_camera.rotation_degrees = Vector3(-16.0, 0.0, 0.0)
	_camera.current = true
	_cam_pivot.add_child(_camera)


func _setup_env() -> void:
	var we: WorldEnvironment = WorldEnvironment.new()
	var env: Environment = Environment.new()
	var sky: Sky = Sky.new()
	var sm: ProceduralSkyMaterial = ProceduralSkyMaterial.new()
	sm.sky_top_color = Color(0.03, 0.04, 0.06)
	sm.sky_horizon_color = Color(0.22, 0.14, 0.09)
	sm.ground_horizon_color = Color(0.16, 0.10, 0.06)
	sm.ground_bottom_color = Color(0.02, 0.02, 0.03)
	sky.sky_material = sm
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.96
	env.glow_enabled = true
	env.glow_intensity = 0.42
	env.glow_strength = 0.85
	env.glow_bloom = 0.14
	env.glow_hdr_threshold = 1.45
	env.ssao_enabled = true
	env.ssao_radius = 1.4
	env.ssao_intensity = 1.8
	env.fog_enabled = true
	env.fog_light_color = Color(0.07, 0.05, 0.04)
	env.fog_density = 0.022
	we.environment = env
	add_child(we)

	var key: DirectionalLight3D = DirectionalLight3D.new()
	key.light_color = Color(1.0, 0.85, 0.62)
	key.light_energy = 1.45
	key.rotation_degrees = Vector3(-36, 38, 0)
	key.shadow_enabled = true
	key.shadow_blur = 1.6
	add_child(key)

	var fill: DirectionalLight3D = DirectionalLight3D.new()
	fill.light_color = Color(0.32, 0.50, 0.58)
	fill.light_energy = 0.55
	fill.rotation_degrees = Vector3(-24, -142, 0)
	add_child(fill)

	var rim: DirectionalLight3D = DirectionalLight3D.new()
	rim.light_color = Color(0.88, 0.68, 0.36)
	rim.light_energy = 0.45
	rim.rotation_degrees = Vector3(-20, 168, 0)
	add_child(rim)


func _build_courtyard() -> void:
	var marble_mat: StandardMaterial3D = StandardMaterial3D.new()
	if ResourceLoader.exists("res://assets/textures/basilica_marble_albedo.png"):
		marble_mat.albedo_texture = load("res://assets/textures/basilica_marble_albedo.png") as Texture2D
	marble_mat.roughness = 0.36
	marble_mat.metallic = 0.18
	marble_mat.uv1_triplanar = true
	marble_mat.uv1_scale = Vector3(0.4, 0.4, 0.4)

	var dark_marble: StandardMaterial3D = StandardMaterial3D.new()
	dark_marble.albedo_color = Color(0.08, 0.10, 0.10)
	dark_marble.roughness = 0.36
	dark_marble.metallic = 0.22

	var stone_cap_mat: StandardMaterial3D = StandardMaterial3D.new()
	if ResourceLoader.exists("res://assets/textures/gothic_wall_albedo.png"):
		stone_cap_mat.albedo_texture = load("res://assets/textures/gothic_wall_albedo.png") as Texture2D
	stone_cap_mat.albedo_color = Color(0.42, 0.40, 0.38)
	stone_cap_mat.roughness = 0.78
	stone_cap_mat.metallic = 0.16
	stone_cap_mat.uv1_triplanar = true
	stone_cap_mat.uv1_scale = Vector3(0.35, 0.35, 0.35)

	var gold_mat: StandardMaterial3D = StandardMaterial3D.new()
	gold_mat.albedo_color = Color(0.72, 0.58, 0.23)
	gold_mat.metallic = 0.88
	gold_mat.roughness = 0.28

	var steel_mat: StandardMaterial3D = StandardMaterial3D.new()
	steel_mat.albedo_color = Color(0.32, 0.35, 0.38)
	steel_mat.metallic = 0.85
	steel_mat.roughness = 0.32

	var shrine_root: Node3D = Node3D.new()
	shrine_root.name = "HeroShrine"
	shrine_root.position = SHRINE_CENTER
	add_child(shrine_root)

	# Stepped circular basilica dais
	var dais: MeshInstance3D = MeshInstance3D.new()
	var dm: CylinderMesh = CylinderMesh.new()
	dm.top_radius = 6.2
	dm.bottom_radius = 6.8
	dm.height = 0.8
	dm.radial_segments = 32
	dais.mesh = dm
	dais.material_override = dark_marble
	dais.position = Vector3(0, -0.4, 0)
	shrine_root.add_child(dais)

	var rim: MeshInstance3D = MeshInstance3D.new()
	var rm: TorusMesh = TorusMesh.new()
	rm.inner_radius = 6.08
	rm.outer_radius = 6.30
	rim.mesh = rm
	rim.material_override = gold_mat
	rim.position = Vector3(0, 0.0, 0)
	shrine_root.add_child(rim)

	# Checkerboard inner tiles
	for gx: int in range(-2, 3):
		for gz: int in range(-2, 3):
			var tile: MeshInstance3D = MeshInstance3D.new()
			var bm: BoxMesh = BoxMesh.new()
			bm.size = Vector3(1.9, 0.08, 1.9)
			tile.mesh = bm
			tile.material_override = marble_mat if (gx + gz) % 2 == 0 else dark_marble
			tile.position = Vector3(float(gx) * 1.95, 0.02, float(gz) * 1.95)
			shrine_root.add_child(tile)

	# 6 Towering Gothic Pillars arranged strictly in a wide rear semicircle (z <= -3.5, radius >= 7.8m)
	var arc_angles_deg: Array[float] = [206.0, 232.0, 258.0, 282.0, 308.0, 334.0]
	var arc_radius: float = 8.4
	for i: int in range(arc_angles_deg.size()):
		var ang: float = deg_to_rad(arc_angles_deg[i])
		var px: float = cos(ang) * arc_radius
		var pz: float = sin(ang) * arc_radius - 0.4
		var p_root: Node3D = Node3D.new()
		p_root.position = Vector3(px, 0.0, pz)
		shrine_root.add_child(p_root)

		var col_base: MeshInstance3D = MeshInstance3D.new()
		var cbm: BoxMesh = BoxMesh.new()
		cbm.size = Vector3(1.38, 0.65, 1.38)
		col_base.mesh = cbm
		col_base.material_override = stone_cap_mat
		col_base.position = Vector3(0, 0.325, 0)
		p_root.add_child(col_base)

		var col: MeshInstance3D = MeshInstance3D.new()
		var cm: CylinderMesh = CylinderMesh.new()
		cm.top_radius = 0.44
		cm.bottom_radius = 0.52
		cm.height = 7.6
		cm.radial_segments = 10
		col.mesh = cm
		col.material_override = marble_mat
		col.position = Vector3(0, 4.45, 0)
		p_root.add_child(col)

		var cap_band: MeshInstance3D = MeshInstance3D.new()
		var gbm: BoxMesh = BoxMesh.new()
		gbm.size = Vector3(1.16, 0.10, 1.16)
		cap_band.mesh = gbm
		cap_band.material_override = gold_mat
		cap_band.position = Vector3(0, 8.20, 0)
		p_root.add_child(cap_band)

		var cap_top: MeshInstance3D = MeshInstance3D.new()
		var ctm: BoxMesh = BoxMesh.new()
		ctm.size = Vector3(1.42, 0.36, 1.42)
		cap_top.mesh = ctm
		cap_top.material_override = stone_cap_mat
		cap_top.position = Vector3(0, 8.43, 0)
		p_root.add_child(cap_top)

	# 4 Flanking Braziers kept outside the camera sightline
	var brazier_positions: Array[Vector3] = [
		Vector3(-3.8, 0.0, -2.6),
		Vector3(3.8, 0.0, -2.6),
		Vector3(-4.2, 0.0, 1.1),
		Vector3(4.2, 0.0, 1.1),
	]
	for bi: int in range(brazier_positions.size()):
		var bpos: Vector3 = brazier_positions[bi]
		var stand: MeshInstance3D = MeshInstance3D.new()
		var sm: CylinderMesh = CylinderMesh.new()
		sm.top_radius = 0.24
		sm.bottom_radius = 0.16
		sm.height = 1.05
		sm.radial_segments = 8
		stand.mesh = sm
		stand.material_override = steel_mat
		stand.position = bpos + Vector3(0, 0.525, 0)
		shrine_root.add_child(stand)

		var bowl: MeshInstance3D = MeshInstance3D.new()
		var bwm: TorusMesh = TorusMesh.new()
		bwm.inner_radius = 0.20
		bwm.outer_radius = 0.28
		bowl.mesh = bwm
		bowl.material_override = gold_mat
		bowl.position = bpos + Vector3(0, 1.06, 0)
		shrine_root.add_child(bowl)

		var flame: MeshInstance3D = MeshInstance3D.new()
		var fm: SphereMesh = SphereMesh.new()
		fm.radius = 0.13
		fm.height = 0.28
		flame.mesh = fm
		var fmat: StandardMaterial3D = StandardMaterial3D.new()
		fmat.albedo_color = Color(1.0, 0.54, 0.16)
		fmat.emission_enabled = true
		fmat.emission = Color(1.0, 0.46, 0.10)
		fmat.emission_energy_multiplier = 2.6
		flame.material_override = fmat
		flame.position = bpos + Vector3(0, 1.20, 0)
		shrine_root.add_child(flame)

		var bl: OmniLight3D = OmniLight3D.new()
		bl.light_color = Color(1.0, 0.58, 0.22)
		bl.light_energy = 2.1
		bl.omni_range = 7.5
		bl.position = bpos + Vector3(0, 1.50, 0)
		shrine_root.add_child(bl)
		_flickers.append({"light": bl, "base": 2.1, "phase": float(bi) * 1.4})

	# Center Aquila Relic Sword Plinth (sculpted stone + antique gold trim)
	var plinth_base: MeshInstance3D = MeshInstance3D.new()
	var pbm: CylinderMesh = CylinderMesh.new()
	pbm.top_radius = 0.72
	pbm.bottom_radius = 0.88
	pbm.height = 0.42
	pbm.radial_segments = 8
	plinth_base.mesh = pbm
	plinth_base.material_override = stone_cap_mat
	plinth_base.position = Vector3(0, 0.21, 0)
	shrine_root.add_child(plinth_base)

	var plinth: MeshInstance3D = MeshInstance3D.new()
	var pm: CylinderMesh = CylinderMesh.new()
	pm.top_radius = 0.56
	pm.bottom_radius = 0.66
	pm.height = 0.48
	pm.radial_segments = 8
	plinth.mesh = pm
	plinth.material_override = dark_marble
	plinth.position = Vector3(0, 0.66, 0)
	shrine_root.add_child(plinth)

	var plinth_trim: MeshInstance3D = MeshInstance3D.new()
	var ptm: TorusMesh = TorusMesh.new()
	ptm.inner_radius = 0.52
	ptm.outer_radius = 0.60
	plinth_trim.mesh = ptm
	plinth_trim.material_override = gold_mat
	plinth_trim.position = Vector3(0, 0.90, 0)
	shrine_root.add_child(plinth_trim)

	_spin_sword = Node3D.new()
	_spin_sword.position = SHRINE_CENTER + Vector3(0, 1.98, 0)
	var blade_core: MeshInstance3D = MeshInstance3D.new()
	var blm: BoxMesh = BoxMesh.new()
	blm.size = Vector3(0.06, 1.65, 0.20)
	blade_core.mesh = blm
	blade_core.material_override = steel_mat
	_spin_sword.add_child(blade_core)

	var blade_edge: MeshInstance3D = MeshInstance3D.new()
	var bem_m: BoxMesh = BoxMesh.new()
	bem_m.size = Vector3(0.03, 1.68, 0.24)
	blade_edge.mesh = bem_m
	var bem: StandardMaterial3D = StandardMaterial3D.new()
	bem.albedo_color = Color(0.95, 0.78, 0.30)
	bem.emission_enabled = true
	bem.emission = Color(1.0, 0.78, 0.26)
	bem.emission_energy_multiplier = 1.65
	blade_edge.material_override = bem
	_spin_sword.add_child(blade_edge)

	var guard: MeshInstance3D = MeshInstance3D.new()
	var gm: BoxMesh = BoxMesh.new()
	gm.size = Vector3(0.12, 0.12, 0.86)
	guard.mesh = gm
	guard.material_override = gold_mat
	guard.position = Vector3(0, -0.78, 0)
	_spin_sword.add_child(guard)

	var hilt: MeshInstance3D = MeshInstance3D.new()
	var hm: CylinderMesh = CylinderMesh.new()
	hm.top_radius = 0.045
	hm.bottom_radius = 0.05
	hm.height = 0.42
	hilt.mesh = hm
	hilt.material_override = steel_mat
	hilt.position = Vector3(0, -1.04, 0)
	_spin_sword.add_child(hilt)
	add_child(_spin_sword)


func _build_heroes_formation() -> void:
	var slots: Array[Dictionary] = [
		{"id": "azrael_varro", "pos": SHRINE_CENTER + Vector3(-1.35, 0.04, 1.35), "yaw": 22.0},
		{"id": "iolan", "pos": SHRINE_CENTER + Vector3(1.55, 0.04, 1.15), "yaw": -24.0},
		{"id": "rusk", "pos": SHRINE_CENTER + Vector3(-2.35, 0.04, -1.15), "yaw": 34.0},
		{"id": "galen", "pos": SHRINE_CENTER + Vector3(2.40, 0.04, -1.25), "yaw": -36.0},
	]
	for slot: Dictionary in slots:
		var actor: UnitActor3D = UnitActor3D.new()
		actor.build({"id": str(slot["id"]), "uid": str(slot["id"]), "facing": Vector2i(0, 1)}, true)
		actor.position = slot["pos"] as Vector3
		actor.rotation_degrees = Vector3(0, float(slot["yaw"]), 0)
		add_child(actor)


func _build_embers() -> void:
	var gp: GPUParticles3D = GPUParticles3D.new()
	gp.amount = 100
	gp.lifetime = 5.5
	gp.preprocess = 2.0
	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(6.0, 2.0, 6.0)
	pm.direction = Vector3(0.1, 1.0, 0.0)
	pm.initial_velocity_min = 0.4
	pm.initial_velocity_max = 1.0
	pm.gravity = Vector3(0, 0.1, 0)
	pm.scale_min = 0.04
	pm.scale_max = 0.10
	pm.color = Color(1.0, 0.78, 0.30)
	gp.process_material = pm
	var sm: SphereMesh = SphereMesh.new()
	sm.radius = 0.5
	sm.height = 1.0
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_color = Color(1.0, 0.80, 0.32)
	mat.emission_enabled = true
	mat.emission = Color(1.0, 0.80, 0.32)
	mat.emission_energy_multiplier = 3.2
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	gp.draw_pass_1 = sm
	gp.material_override = mat
	gp.position = Vector3(0, 1.2, 0)
	add_child(gp)


func _process(dt: float) -> void:
	_time += dt
	if _cam_pivot != null:
		_cam_pivot.rotation.y = sin(_time * 0.22) * deg_to_rad(13.0)
	if _spin_sword != null:
		_spin_sword.rotation.y += dt * 0.65
		_spin_sword.position.y = 1.98 + sin(_time * 2.0) * 0.09
	for f: Dictionary in _flickers:
		var l: OmniLight3D = f["light"] as OmniLight3D
		if l != null:
			l.light_energy = float(f["base"]) * (0.86 + 0.14 * sin(_time * 6.5 + float(f["phase"])))
