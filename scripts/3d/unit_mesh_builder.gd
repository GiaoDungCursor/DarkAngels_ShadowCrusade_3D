class_name UnitMeshBuilder
extends RefCounted

const MeshSculptor = preload("res://scripts/3d/mesh_sculptor.gd")

const BASE_HEIGHT: float = 0.14
const BASE_TOP_Y: float = 0.14
const CUSTOM_MODEL_DIR: String = "res://assets/models/custom/"

static var _ceramite_normal: Texture2D = null
static var _ceramite_rough: Texture2D = null
static var _contact_shadow_tex: Texture2D = null
static var _mat_loaded: bool = false
static var _glb_cache: Dictionary = {}


static func _ensure_textures() -> void:
	if _mat_loaded:
		return
	_mat_loaded = true
	if ResourceLoader.exists("res://assets/textures/ceramite_normal.png"):
		_ceramite_normal = load("res://assets/textures/ceramite_normal.png") as Texture2D
	if ResourceLoader.exists("res://assets/textures/ceramite_rough.png"):
		_ceramite_rough = load("res://assets/textures/ceramite_rough.png") as Texture2D


static func _make_ceramite_mat(col: Color, metallic: float = 0.10, rough: float = 0.68) -> StandardMaterial3D:
	_ensure_textures()
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = col
	m.metallic = metallic
	m.roughness = rough
	if _ceramite_normal != null:
		m.normal_enabled = true
		m.normal_texture = _ceramite_normal
		m.normal_scale = 1.35
	if _ceramite_rough != null:
		m.roughness_texture = _ceramite_rough
	m.uv1_triplanar = true
	m.uv1_scale = Vector3(1.5, 1.5, 1.5)
	return m


static func _make_metal_mat(col: Color, metallic: float = 0.68, rough: float = 0.44) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = col
	m.metallic = metallic
	m.roughness = rough
	return m


static func _make_cloth_mat(col: Color) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = col
	m.roughness = 0.94
	m.metallic = 0.0
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


static func _make_organic_mat(col: Color, rough: float = 0.84, clearcoat: float = 0.0) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = col
	m.roughness = rough
	m.metallic = 0.02
	if clearcoat > 0.01:
		m.clearcoat_enabled = true
		m.clearcoat = clearcoat
		m.clearcoat_roughness = 0.42
	return m


static func _make_emissive_mat(col: Color, energy: float = 1.85) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = col
	m.emission_enabled = true
	m.emission = col
	m.emission_energy_multiplier = energy
	m.roughness = 0.35
	return m


static func _add_mesh(parent: Node3D, mesh: Mesh, mat: Material, pos: Vector3, rot_deg: Vector3 = Vector3.ZERO, hit_meshes: Array = [], scale_v: Vector3 = Vector3.ONE) -> MeshInstance3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	mi.rotation_degrees = rot_deg
	mi.scale = scale_v
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	parent.add_child(mi)
	hit_meshes.append(mi)
	return mi


static func _cyl(r_top: float, r_bot: float, h: float, segs: int = 12) -> CylinderMesh:
	var cm: CylinderMesh = CylinderMesh.new()
	cm.top_radius = r_top
	cm.bottom_radius = r_bot
	cm.height = h
	cm.radial_segments = segs
	return cm


static func _box(sx: float, sy: float, sz: float) -> BoxMesh:
	var bm: BoxMesh = BoxMesh.new()
	bm.size = Vector3(sx, sy, sz)
	return bm


static func _sphere(r: float, segs: int = 12) -> SphereMesh:
	var sm: SphereMesh = SphereMesh.new()
	sm.radius = r
	sm.height = r * 2.0
	sm.radial_segments = segs
	sm.rings = max(6, segs / 2)
	return sm


static func build_unit(data: Dictionary, is_hero: bool) -> Dictionary:
	var root: Node3D = Node3D.new()
	var unit_id: String = str(data.get("id", data.get("kind", "ork_boy")))
	var is_boss: bool = bool(data.get("is_boss", false))
	var base_radius: float = 1.06 if is_boss else (0.76 if is_hero else 0.72)
	var accent_col: Color = data.get("accent_color", data.get("accent", Color(0.84, 0.72, 0.38)))

	var base_group: Node3D = _build_tabletop_base(base_radius, is_hero, is_boss, accent_col)
	root.add_child(base_group)

	var select_ring: MeshInstance3D = _build_select_ring(base_radius, is_hero, is_boss)
	root.add_child(select_ring)

	var body_pivot: Node3D = Node3D.new()
	body_pivot.name = "BodyPivot"
	body_pivot.position = Vector3(0.0, BASE_TOP_Y, 0.0)
	root.add_child(body_pivot)

	var hit_meshes: Array = []
	var anim_player: AnimationPlayer = null
	var anim_map: Dictionary = {}
	var joints: Dictionary = {}
	var target_h: float = 1.95
	match unit_id:
		"fallen_lord":
			target_h = 2.68
		"soren":
			target_h = 2.18
		"azrael_varro":
			target_h = 2.16
		"chaos_havoc":
			target_h = 2.14
		"marek":
			target_h = 2.12
		"iolan", "rusk", "galen":
			target_h = 2.10
		"heretic_astartes":
			target_h = 2.06
		_:
			target_h = 2.85 if is_boss else (2.10 if is_hero else 1.95)
	var aura_col: Color = accent_col
	var aura_energy: float = 0.0

	var model_root: Node3D = null

	# Priority 1: Drop-in custom 3D .glb model auto-loader (statically cached to prevent reload stalls)
	var custom_path: String = "%s%s.glb" % [CUSTOM_MODEL_DIR, unit_id]
	var packed: PackedScene = null
	if _glb_cache.has(custom_path):
		packed = _glb_cache[custom_path] as PackedScene
	elif ResourceLoader.exists(custom_path):
		packed = load(custom_path) as PackedScene
		if packed != null:
			_glb_cache[custom_path] = packed
	if packed != null:
		var inst: Node = packed.instantiate()
		if inst is Node3D:
			model_root = inst as Node3D
			_normalize_custom_model(model_root, target_h, hit_meshes)
			body_pivot.add_child(model_root)
			anim_player = _find_animation_player(model_root)
			if anim_player != null:
				anim_map = _build_anim_map(anim_player)
			var aura_info: Dictionary = _get_unit_aura_info(unit_id, is_boss, accent_col)
			aura_col = aura_info["aura_col"] as Color
			aura_energy = float(aura_info["aura_energy"])

	# Priority 2: Full-3D Sculpted & Articulated Warhammer Miniature
	if model_root == null:
		model_root = Node3D.new()
		model_root.name = "Model3D"
		body_pivot.add_child(model_root)

		match unit_id:
			"azrael_varro", "iolan", "marek", "rusk", "soren", "galen":
				var info: Dictionary = _build_space_marine_3d(model_root, unit_id, false, hit_meshes)
				joints = info["joints"] as Dictionary
				target_h = float(info["height"])
				aura_col = info["aura_col"] as Color
				aura_energy = float(info["aura_energy"])
			"heretic_astartes", "chaos_havoc", "fallen_lord":
				var info_c: Dictionary = _build_space_marine_3d(model_root, unit_id, true, hit_meshes)
				joints = info_c["joints"] as Dictionary
				target_h = float(info_c["height"])
				aura_col = info_c["aura_col"] as Color
				aura_energy = float(info_c["aura_energy"])
			"ork_boy", "ork_loota", "ork_nob", "ork_warboss":
				var info_o: Dictionary = _build_ork_3d(model_root, unit_id, hit_meshes)
				joints = info_o["joints"] as Dictionary
				target_h = float(info_o["height"])
				aura_col = info_o["aura_col"] as Color
				aura_energy = float(info_o["aura_energy"])
			"cultist":
				var info_cu: Dictionary = _build_cultist_3d(model_root, hit_meshes)
				joints = info_cu["joints"] as Dictionary
				target_h = float(info_cu["height"])
				aura_col = Color(0.35, 0.96, 0.45)
				aura_energy = 0.0
			"genestealer", "broodlord":
				var info_t: Dictionary = _build_tyranid_3d(model_root, unit_id == "broodlord", hit_meshes)
				joints = info_t["joints"] as Dictionary
				target_h = float(info_t["height"])
				aura_col = info_t["aura_col"] as Color
				aura_energy = float(info_t["aura_energy"])
			_:
				var info_fb: Dictionary = _build_ork_3d(model_root, "ork_boy", hit_meshes)
				joints = info_fb["joints"] as Dictionary
				target_h = float(info_fb["height"])

	# Chaos Gate glowing Stun Halo (hidden until unit is stunned/executable)
	var stun_halo: Node3D = _build_stun_halo(target_h + 0.24, is_boss)
	root.add_child(stun_halo)

	var aura_light: OmniLight3D = null
	if aura_energy > 0.01:
		aura_light = OmniLight3D.new()
		aura_light.light_color = aura_col
		aura_light.light_energy = aura_energy
		aura_light.omni_range = 3.8 if is_boss else 2.5
		aura_light.omni_attenuation = 1.6
		aura_light.position = Vector3(0.0, target_h * 0.62, 0.35)
		aura_light.shadow_enabled = false
		body_pivot.add_child(aura_light)

	return {
		"root": root,
		"body_pivot": body_pivot,
		"model_root": model_root,
		"joints": joints,
		"stun_halo": stun_halo,
		"target_h": target_h,
		"anim_player": anim_player,
		"anim_map": anim_map,
		"select_ring": select_ring,
		"aura_light": aura_light,
		"hit_meshes": hit_meshes,
		"is_boss": is_boss
	}


static func _build_stun_halo(y_pos: float, is_boss: bool) -> Node3D:
	var halo: Node3D = Node3D.new()
	halo.name = "StunHalo"
	halo.position = Vector3(0.0, y_pos, 0.0)
	halo.visible = false

	var r_outer: float = 0.72 if is_boss else 0.50
	var gold_glow: StandardMaterial3D = _make_emissive_mat(Color(1.0, 0.76, 0.16), 2.2)
	var ring: MeshInstance3D = MeshInstance3D.new()
	var tm: TorusMesh = TorusMesh.new()
	tm.inner_radius = r_outer - 0.055
	tm.outer_radius = r_outer
	tm.rings = 28
	tm.ring_segments = 8
	ring.mesh = tm
	ring.material_override = gold_glow
	halo.add_child(ring)

	for i: int in range(3):
		var ang: float = float(i) * (TAU / 3.0)
		var pip: MeshInstance3D = MeshInstance3D.new()
		var pm: PrismMesh = PrismMesh.new()
		pm.size = Vector3(0.16, 0.22, 0.08)
		pip.mesh = pm
		pip.material_override = gold_glow
		pip.position = Vector3(cos(ang) * r_outer, 0.14, sin(ang) * r_outer)
		pip.rotation_degrees = Vector3(180.0, rad_to_deg(-ang), 0.0)
		halo.add_child(pip)
	return halo


# ---------- 1. Dark Angels & Chaos Space Marines ----------

static func _build_space_marine_3d(parent: Node3D, id: String, is_chaos: bool, hit_meshes: Array) -> Dictionary:
	var scale_mult: float = 1.0
	var primary: Color = Color(0.10, 0.27, 0.16)
	var secondary: Color = Color(0.08, 0.20, 0.12)
	var cloth_col: Color = Color(0.10, 0.22, 0.14)
	var trim_col: Color = Color(0.76, 0.62, 0.26)
	var glow_col: Color = Color(0.24, 0.92, 1.0)
	var eye_col: Color = Color(1.0, 0.22, 0.18)
	var is_term: bool = false
	var has_hood: bool = true
	var has_cape: bool = false
	var aura_col: Color = trim_col
	var aura_energy: float = 0.0

	match id:
		"azrael_varro":
			primary = Color(0.62, 0.56, 0.44)
			secondary = Color(0.48, 0.43, 0.34)
			cloth_col = Color(0.08, 0.21, 0.12)
			trim_col = Color(0.72, 0.55, 0.22)
			glow_col = Color(0.95, 0.72, 0.24)
			eye_col = Color(0.96, 0.22, 0.16)
			is_term = true
			has_cape = true
			scale_mult = 1.09
			aura_col = Color(0.95, 0.72, 0.28)
			aura_energy = 0.28
		"iolan":
			primary = Color(0.08, 0.23, 0.14)
			secondary = Color(0.06, 0.17, 0.10)
			cloth_col = Color(0.11, 0.17, 0.12)
			trim_col = Color(0.68, 0.52, 0.22)
			glow_col = Color(0.18, 0.84, 0.96)
			eye_col = Color(0.20, 0.88, 0.98)
			aura_col = glow_col
			aura_energy = 0.34
		"marek":
			primary = Color(0.64, 0.60, 0.52)
			secondary = Color(0.46, 0.44, 0.39)
			cloth_col = Color(0.09, 0.22, 0.13)
			trim_col = Color(0.64, 0.52, 0.26)
			glow_col = Color(0.20, 0.86, 0.46)
			eye_col = Color(0.20, 0.86, 0.46)
			aura_col = glow_col
			aura_energy = 0.26
		"rusk":
			primary = Color(0.10, 0.11, 0.14)
			secondary = Color(0.06, 0.07, 0.09)
			cloth_col = Color(0.11, 0.09, 0.11)
			trim_col = Color(0.58, 0.20, 0.18)
			glow_col = Color(0.62, 0.36, 0.96)
			eye_col = Color(0.96, 0.24, 0.18)
			has_cape = true
			aura_col = Color(0.62, 0.34, 0.96)
			aura_energy = 0.22
		"soren":
			primary = Color(0.09, 0.24, 0.14)
			secondary = Color(0.06, 0.17, 0.10)
			trim_col = Color(0.70, 0.54, 0.22)
			glow_col = Color(0.96, 0.62, 0.20)
			eye_col = Color(0.96, 0.22, 0.16)
			has_hood = false
			scale_mult = 1.05
			aura_col = Color(0.96, 0.66, 0.24)
			aura_energy = 0.16
		"galen":
			primary = Color(0.11, 0.21, 0.40)
			secondary = Color(0.08, 0.15, 0.30)
			cloth_col = Color(0.54, 0.48, 0.38)
			trim_col = Color(0.70, 0.56, 0.26)
			glow_col = Color(0.28, 0.80, 0.98)
			eye_col = Color(0.36, 0.88, 1.0)
			has_cape = true
			aura_col = glow_col
			aura_energy = 0.32
		"heretic_astartes":
			primary = Color(0.34, 0.08, 0.09)
			secondary = Color(0.20, 0.05, 0.06)
			cloth_col = Color(0.12, 0.10, 0.10)
			trim_col = Color(0.62, 0.44, 0.20)
			glow_col = Color(0.92, 0.30, 0.12)
			eye_col = Color(0.96, 0.24, 0.12)
			aura_col = glow_col
			aura_energy = 0.18
		"chaos_havoc":
			primary = Color(0.26, 0.07, 0.13)
			secondary = Color(0.14, 0.05, 0.08)
			trim_col = Color(0.64, 0.48, 0.20)
			glow_col = Color(0.92, 0.24, 0.72)
			eye_col = Color(0.96, 0.22, 0.18)
			has_hood = false
			scale_mult = 1.06
			aura_col = glow_col
			aura_energy = 0.22
		"fallen_lord":
			primary = Color(0.08, 0.08, 0.11)
			secondary = Color(0.05, 0.05, 0.08)
			cloth_col = Color(0.36, 0.06, 0.09)
			trim_col = Color(0.64, 0.48, 0.20)
			glow_col = Color(0.90, 0.18, 0.84)
			eye_col = Color(0.96, 0.18, 0.20)
			is_term = true
			has_cape = true
			scale_mult = 1.32
			aura_col = glow_col
			aura_energy = 0.56

	var armor_mat: StandardMaterial3D = _make_ceramite_mat(primary, 0.08, 0.68)
	var armor_dark_mat: StandardMaterial3D = _make_ceramite_mat(secondary, 0.12, 0.72)
	var metal_mat: StandardMaterial3D = _make_metal_mat(Color(0.19, 0.20, 0.22), 0.70, 0.48)
	var trim_mat: StandardMaterial3D = _make_metal_mat(trim_col, 0.60, 0.44)
	var cloth_mat: StandardMaterial3D = _make_cloth_mat(cloth_col)
	var glow_mat: StandardMaterial3D = _make_emissive_mat(glow_col, 1.85)
	var eye_mat: StandardMaterial3D = _make_emissive_mat(eye_col, 2.2)
	var bone_mat: StandardMaterial3D = _make_organic_mat(Color(0.66, 0.59, 0.46), 0.82)

	var rig: Node3D = Node3D.new()
	rig.scale = Vector3.ONE * scale_mult
	parent.add_child(rig)

	var pelvis: Node3D = Node3D.new()
	pelvis.position = Vector3(0.0, 0.86, 0.0)
	rig.add_child(pelvis)

	# Heavy Space Marine Legs (chunkier heroic scale flared greaves!)
	var greave_mesh: ArrayMesh = MeshSculptor.loft_profile([
		{"y": 0.0, "rx": 0.160, "rz": 0.175},
		{"y": 0.18, "rx": 0.145, "rz": 0.155},
		{"y": 0.40, "rx": 0.128, "rz": 0.138},
		{"y": 0.46, "rx": 0.140, "rz": 0.148}
	], 12, true, true, "sm_greave_v2")
	var thigh_mesh: ArrayMesh = MeshSculptor.loft_profile([
		{"y": 0.0, "rx": 0.130, "rz": 0.135},
		{"y": 0.30, "rx": 0.148, "rz": 0.150}
	], 10, true, true, "sm_thigh_v2")
	var boot_mesh: ArrayMesh = MeshSculptor.make_beveled_box(Vector3(0.28, 0.13, 0.40), 0.03)

	var left_leg: Node3D = Node3D.new()
	left_leg.position = Vector3(-0.21, 0.0, 0.0)
	pelvis.add_child(left_leg)
	var right_leg: Node3D = Node3D.new()
	right_leg.position = Vector3(0.21, 0.0, 0.0)
	pelvis.add_child(right_leg)

	for lp: Node3D in [left_leg, right_leg]:
		_add_mesh(lp, thigh_mesh, armor_dark_mat, Vector3(0.0, -0.30, 0.0), Vector3.ZERO, hit_meshes)
		_add_mesh(lp, greave_mesh, armor_mat, Vector3(0.0, -0.76, 0.0), Vector3.ZERO, hit_meshes)
		_add_mesh(lp, MeshSculptor.make_beveled_box(Vector3(0.16, 0.16, 0.08), 0.025), trim_mat, Vector3(0.0, -0.33, 0.13), Vector3.ZERO, hit_meshes) # armored kneepad
		_add_mesh(lp, boot_mesh, armor_mat, Vector3(0.0, -0.80, 0.07), Vector3.ZERO, hit_meshes)

	# Waist belt + tactical pouches + gold buckle + front loin tabard
	_add_mesh(pelvis, MeshSculptor.make_beveled_box(Vector3(0.56, 0.15, 0.38), 0.025), armor_dark_mat, Vector3(0.0, 0.04, 0.0), Vector3.ZERO, hit_meshes)
	_add_mesh(pelvis, _box(0.15, 0.13, 0.08), trim_mat, Vector3(0.0, 0.04, 0.20), Vector3.ZERO, hit_meshes)
	for px: float in [-0.24, 0.24]:
		_add_mesh(pelvis, MeshSculptor.make_beveled_box(Vector3(0.12, 0.14, 0.10), 0.015), metal_mat, Vector3(px, 0.03, 0.17), Vector3.ZERO, hit_meshes)
	if has_hood or id == "galen" or id == "marek" or is_term:
		_add_mesh(pelvis, MeshSculptor.make_cape(0.26, 0.34, 0.64, -0.04, 6, 5), cloth_mat, Vector3(0.0, 0.02, 0.19), Vector3.ZERO, hit_meshes)

	# Torso cuirass
	var torso: Node3D = Node3D.new()
	torso.position = Vector3(0.0, 0.10, 0.0)
	pelvis.add_child(torso)

	var chest_rx: float = 0.36 if is_term else 0.31
	var chest_rz: float = 0.27 if is_term else 0.23
	var chest_mesh: ArrayMesh = MeshSculptor.loft_profile([
		{"y": 0.0, "rx": 0.22, "rz": 0.17},
		{"y": 0.20, "rx": chest_rx * 0.90, "rz": chest_rz * 0.92, "oz": 0.02},
		{"y": 0.44, "rx": chest_rx, "rz": chest_rz, "oz": 0.03},
		{"y": 0.56, "rx": chest_rx * 0.78, "rz": chest_rz * 0.76}
	], 14, true, true, "sm_chest_%s" % ("t" if is_term else "n"))
	_add_mesh(torso, chest_mesh, armor_mat, Vector3.ZERO, Vector3.ZERO, hit_meshes)

	# Chest Aquila / Chaos emblem wings
	var aquila_wing: ArrayMesh = MeshSculptor.make_wing_fin(0.20, 0.08, 0.03)
	_add_mesh(torso, aquila_wing, trim_mat, Vector3(0.04, 0.36, chest_rz + 0.02), Vector3(0.0, 0.0, -6.0), hit_meshes)
	_add_mesh(torso, aquila_wing, trim_mat, Vector3(-0.04, 0.36, chest_rz + 0.02), Vector3(0.0, 180.0, -6.0), hit_meshes)
	_add_mesh(torso, _sphere(0.055, 8), trim_mat if not is_chaos else glow_mat, Vector3(0.0, 0.36, chest_rz + 0.03), Vector3.ZERO, hit_meshes)

	# Raised Terminator / Gravis hood gorget carapace
	if is_term or id == "soren" or id == "galen":
		var hood_arch: ArrayMesh = MeshSculptor.make_pauldron(0.24 if is_term else 0.20, 2.2, 0.32, 10)
		_add_mesh(torso, hood_arch, armor_mat, Vector3(0.0, 0.58, -0.02), Vector3(0.0, 0.0, 0.0), hit_meshes)

	# Power Backpack with twin vents
	var pack_pos: Vector3 = Vector3(0.0, 0.34, -chest_rz - 0.12)
	_add_mesh(torso, MeshSculptor.make_beveled_box(Vector3(0.42, 0.44, 0.22), 0.03), armor_dark_mat, pack_pos, Vector3.ZERO, hit_meshes)
	for sx: float in [-0.21, 0.21]:
		_add_mesh(torso, _cyl(0.085, 0.075, 0.24, 10), metal_mat, pack_pos + Vector3(sx, 0.16, -0.02), Vector3(0.0, 0.0, -18.0 if sx > 0 else 18.0), hit_meshes)
		_add_mesh(torso, _sphere(0.072, 8), glow_mat if (is_chaos and id != "heretic_astartes") else trim_mat, pack_pos + Vector3(sx * 1.15, 0.28, -0.02), Vector3.ZERO, hit_meshes)

	# Flowing Cape pivot
	var cape_pivot: Node3D = Node3D.new()
	cape_pivot.position = Vector3(0.0, 0.52, -chest_rz - 0.02)
	torso.add_child(cape_pivot)
	if has_cape:
		_add_mesh(cape_pivot, MeshSculptor.make_cape(0.56, 0.92, 1.38, 0.36, 10, 8), cloth_mat, Vector3.ZERO, Vector3.ZERO, hit_meshes)

	# Head / Helmet / Hood / Wings / Horns
	var head: Node3D = Node3D.new()
	head.position = Vector3(0.0, 0.62, 0.04)
	torso.add_child(head)
	_add_mesh(head, _cyl(0.11, 0.12, 0.10, 10), armor_dark_mat, Vector3(0.0, -0.02, 0.0), Vector3.ZERO, hit_meshes)
	var helm_mesh: ArrayMesh = MeshSculptor.loft_profile([
		{"y": 0.0, "rx": 0.13, "rz": 0.15},
		{"y": 0.12, "rx": 0.14, "rz": 0.16, "oz": 0.02},
		{"y": 0.24, "rx": 0.12, "rz": 0.13},
		{"y": 0.30, "rx": 0.06, "rz": 0.08}
	], 12, true, true, "sm_helm")
	_add_mesh(head, helm_mesh, armor_mat, Vector3(0.0, 0.02, 0.0), Vector3.ZERO, hit_meshes)
	# Glowing visor eye lenses
	for ex: float in [-0.055, 0.055]:
		_add_mesh(head, _box(0.055, 0.026, 0.04), eye_mat, Vector3(ex, 0.165, 0.155), Vector3(0.0, 0.0, -12.0 if ex > 0 else 12.0), hit_meshes)
	# Respirator grill
	_add_mesh(head, _cyl(0.05, 0.06, 0.07, 8), metal_mat, Vector3(0.0, 0.08, 0.155), Vector3(90.0, 0.0, 0.0), hit_meshes)

	if has_hood:
		var hood_cowl: ArrayMesh = MeshSculptor.make_pauldron(0.175, 2.75, 0.34, 12)
		_add_mesh(head, hood_cowl, cloth_mat, Vector3(0.0, 0.14, -0.01), Vector3(-6.0, 0.0, 0.0), hit_meshes)

	# Winged Helm Crest (Azrael Varro & Fallen Lord Malakor — swept classic heraldic wings!)
	if id == "azrael_varro" or id == "fallen_lord":
		var wing_m: ArrayMesh = MeshSculptor.make_wing_fin(0.30, 0.24, 0.04)
		var crest_y: float = 0.78 if is_term else 0.68
		_add_mesh(torso, wing_m, trim_mat, Vector3(0.10, crest_y, -0.06), Vector3(-6.0, -52.0, -18.0), hit_meshes)
		_add_mesh(torso, wing_m, trim_mat, Vector3(-0.10, crest_y, -0.06), Vector3(-6.0, 232.0, -18.0), hit_meshes)

	# Chaos Curved Horns
	if is_chaos:
		for sx: float in [-1.0, 1.0]:
			var horn: ArrayMesh = MeshSculptor.loft_profile([
				{"y": 0.0, "rx": 0.045, "rz": 0.045},
				{"y": 0.14, "rx": 0.032, "rz": 0.032, "ox": sx * 0.08, "oz": 0.04},
				{"y": 0.28, "rx": 0.010, "rz": 0.010, "ox": sx * 0.14, "oz": 0.12}
			], 8, true, true, "chaos_horn_%.0f" % sx)
			_add_mesh(head, horn, bone_mat, Vector3(sx * 0.12, 0.22, 0.0), Vector3.ZERO, hit_meshes)

	# Arms + Iconic Snugly Seated Domed Warhammer Pauldrons
	var left_arm: Node3D = Node3D.new()
	left_arm.position = Vector3(-chest_rx - 0.03, 0.44, 0.0)
	torso.add_child(left_arm)
	var right_arm: Node3D = Node3D.new()
	right_arm.position = Vector3(chest_rx + 0.03, 0.44, 0.0)
	torso.add_child(right_arm)

	var p_rad: float = 0.25 if is_term else 0.22
	var pauldron_mesh: ArrayMesh = MeshSculptor.make_pauldron(p_rad, 2.55, 0.36 if is_term else 0.32, 12)
	var upper_arm: ArrayMesh = MeshSculptor.loft_profile([{"y": -0.28, "rx": 0.105, "rz": 0.105}, {"y": 0.0, "rx": 0.125, "rz": 0.125}], 10, true, true, "sm_uarm_v2")
	var gauntlet: ArrayMesh = MeshSculptor.loft_profile([{"y": -0.34, "rx": 0.115, "rz": 0.120}, {"y": 0.0, "rx": 0.100, "rz": 0.102}], 10, true, true, "sm_gauntlet_v2")

	for pair: Array in [[left_arm, -1.0], [right_arm, 1.0]]:
		var arm: Node3D = pair[0] as Node3D
		var side: float = float(pair[1])
		_add_mesh(arm, pauldron_mesh, armor_mat, Vector3(side * 0.01, 0.02, 0.0), Vector3(0.0, 0.0, -side * 16.0), hit_meshes)
		# Pauldron metallic edge trim
		_add_mesh(arm, pauldron_mesh, trim_mat, Vector3(side * 0.015, 0.022, 0.0), Vector3(0.0, 0.0, -side * 16.0), hit_meshes, Vector3(1.03, 1.02, 1.05))
		if is_chaos:
			for sp_z: float in [-0.10, 0.0, 0.10]:
				_add_mesh(arm, _cyl(0.008, 0.032, 0.18, 6), metal_mat, Vector3(side * 0.12, 0.24, sp_z), Vector3(sp_z * 90.0, 0.0, -side * 26.0), hit_meshes)
		_add_mesh(arm, upper_arm, armor_dark_mat, Vector3(0.0, -0.02, 0.0), Vector3.ZERO, hit_meshes)
		_add_mesh(arm, gauntlet, armor_mat, Vector3(0.0, -0.26, 0.08), Vector3(-28.0, 0.0, 0.0), hit_meshes)

	# Bespoke Iconic Weapons per Hero / Chaos Unit
	match id:
		"azrael_varro", "fallen_lord":
			# Blazing Power Greatsword (right hand) + Wrist Storm Bolter (left hand)
			var sword_len: float = 1.48 if id == "fallen_lord" else 1.28
			var blade: ArrayMesh = MeshSculptor.make_blade(sword_len, 0.17, 0.055, 0.24)
			var wp_r: Node3D = Node3D.new()
			wp_r.position = Vector3(0.02, -0.50, 0.24)
			wp_r.rotation_degrees = Vector3(-54.0, 0.0, -10.0)
			right_arm.add_child(wp_r)
			_add_mesh(wp_r, _cyl(0.032, 0.036, 0.28, 8), trim_mat, Vector3(0.0, -0.06, 0.0), Vector3.ZERO, hit_meshes)
			_add_mesh(wp_r, _box(0.32, 0.06, 0.08), trim_mat, Vector3(0.0, 0.09, 0.0), Vector3.ZERO, hit_meshes)
			_add_mesh(wp_r, blade, glow_mat, Vector3(0.0, 0.12, 0.0), Vector3.ZERO, hit_meshes)
			# Left wrist Storm Bolter
			_add_mesh(left_arm, MeshSculptor.make_beveled_box(Vector3(0.18, 0.16, 0.56), 0.025), metal_mat, Vector3(-0.04, -0.44, 0.34), Vector3(0.0, 0.0, 0.0), hit_meshes)
			for bx: float in [-0.04, 0.04]:
				_add_mesh(left_arm, _cyl(0.028, 0.028, 0.22, 8), trim_mat, Vector3(-0.04 + bx, -0.42, 0.68), Vector3(90.0, 0.0, 0.0), hit_meshes)
			right_arm.rotation_degrees = Vector3(-16.0, 0.0, 10.0)
			left_arm.rotation_degrees = Vector3(-24.0, 0.0, -6.0)

		"iolan", "heretic_astartes":
			# Heavy Plasma Incinerator held forward with vivid glowing coil chamber
			var plasma_r: Node3D = Node3D.new()
			plasma_r.position = Vector3(-0.10, -0.46, 0.36)
			right_arm.add_child(plasma_r)
			_add_mesh(plasma_r, MeshSculptor.make_beveled_box(Vector3(0.16, 0.20, 0.88), 0.025), metal_mat, Vector3.ZERO, Vector3.ZERO, hit_meshes)
			_add_mesh(plasma_r, _box(0.18, 0.09, 0.42), glow_mat, Vector3(0.0, 0.10, 0.06), Vector3.ZERO, hit_meshes)
			_add_mesh(plasma_r, _cyl(0.046, 0.046, 0.26, 10), metal_mat, Vector3(0.0, 0.02, 0.52), Vector3(90.0, 0.0, 0.0), hit_meshes)
			right_arm.rotation_degrees = Vector3(-26.0, -14.0, 4.0)
			left_arm.rotation_degrees = Vector3(-34.0, 22.0, -6.0)

		"marek":
			# Apothecary Narthecium medical gauntlet + glowing emerald vial + servo surgical arm + bolt pistol
			_add_mesh(right_arm, MeshSculptor.make_beveled_box(Vector3(0.15, 0.15, 0.38), 0.02), metal_mat, Vector3(0.03, -0.44, 0.30), Vector3.ZERO, hit_meshes)
			_add_mesh(right_arm, _cyl(0.045, 0.045, 0.20, 10), glow_mat, Vector3(0.03, -0.34, 0.34), Vector3(90.0, 0.0, 0.0), hit_meshes)
			# Servo-arm rising over right shoulder
			_add_mesh(torso, _cyl(0.03, 0.036, 0.44, 8), metal_mat, Vector3(0.28, 0.72, -0.18), Vector3(16.0, 0.0, -12.0), hit_meshes)
			_add_mesh(torso, _sphere(0.075, 10), glow_mat, Vector3(0.32, 0.94, -0.06), Vector3.ZERO, hit_meshes)
			# Compact Bolt Pistol left hand
			_add_mesh(left_arm, MeshSculptor.make_beveled_box(Vector3(0.11, 0.14, 0.38), 0.02), metal_mat, Vector3(0.0, -0.46, 0.28), Vector3.ZERO, hit_meshes)
			right_arm.rotation_degrees = Vector3(-20.0, 0.0, 6.0)
			left_arm.rotation_degrees = Vector3(-28.0, 0.0, -4.0)

		"rusk":
			# Dual crackling Ravenwing Lightning Claws (3 blades per gauntlet!)
			var claw_m: ArrayMesh = MeshSculptor.make_blade(0.54, 0.048, 0.025, 0.36)
			for pair_c: Array in [[left_arm, -1.0], [right_arm, 1.0]]:
				var arm_c: Node3D = pair_c[0] as Node3D
				for ox: float in [-0.055, 0.0, 0.055]:
					_add_mesh(arm_c, claw_m, glow_mat, Vector3(ox, -0.52, 0.32), Vector3(72.0, 0.0, 0.0), hit_meshes)
			left_arm.rotation_degrees = Vector3(-24.0, 12.0, -14.0)
			right_arm.rotation_degrees = Vector3(-16.0, -12.0, 14.0)

		"soren":
			# Twin-Barrel Heavy Bolter + Brass Ammo Feed Belt
			var hb: Node3D = Node3D.new()
			hb.position = Vector3(-0.08, -0.48, 0.38)
			right_arm.add_child(hb)
			_add_mesh(hb, MeshSculptor.make_beveled_box(Vector3(0.22, 0.24, 0.96), 0.025), metal_mat, Vector3.ZERO, Vector3.ZERO, hit_meshes)
			for by: float in [-0.05, 0.05]:
				_add_mesh(hb, _cyl(0.040, 0.040, 0.34, 10), trim_mat, Vector3(0.0, by, 0.56), Vector3(90.0, 0.0, 0.0), hit_meshes)
			_add_mesh(hb, _box(0.14, 0.16, 0.24), trim_mat, Vector3(0.18, -0.06, -0.10), Vector3.ZERO, hit_meshes)
			right_arm.rotation_degrees = Vector3(-22.0, -12.0, 4.0)
			left_arm.rotation_degrees = Vector3(-32.0, 20.0, -4.0)

		"galen":
			# Tall Ornate Runic Force Staff crowned with glowing cyan crystal & wings
			var staff: Node3D = Node3D.new()
			staff.position = Vector3(0.06, -0.48, 0.26)
			staff.rotation_degrees = Vector3(-12.0, 0.0, -8.0)
			right_arm.add_child(staff)
			_add_mesh(staff, _cyl(0.032, 0.036, 1.92, 10), metal_mat, Vector3(0.0, 0.42, 0.0), Vector3.ZERO, hit_meshes)
			var wing_s: ArrayMesh = MeshSculptor.make_wing_fin(0.22, 0.24, 0.03)
			_add_mesh(staff, wing_s, trim_mat, Vector3(0.02, 1.28, 0.0), Vector3(0.0, 0.0, 0.0), hit_meshes)
			_add_mesh(staff, wing_s, trim_mat, Vector3(-0.02, 1.28, 0.0), Vector3(0.0, 180.0, 0.0), hit_meshes)
			_add_mesh(staff, _sphere(0.12, 10), glow_mat, Vector3(0.0, 1.44, 0.0), Vector3.ZERO, hit_meshes)
			right_arm.rotation_degrees = Vector3(-14.0, 0.0, 8.0)
			left_arm.rotation_degrees = Vector3(-36.0, 10.0, -10.0)

		"chaos_havoc":
			# Massive Corrupted Warp Lascannon
			var lc: Node3D = Node3D.new()
			lc.position = Vector3(-0.08, -0.46, 0.44)
			right_arm.add_child(lc)
			_add_mesh(lc, MeshSculptor.make_beveled_box(Vector3(0.22, 0.24, 1.06), 0.025), metal_mat, Vector3.ZERO, Vector3.ZERO, hit_meshes)
			_add_mesh(lc, _cyl(0.068, 0.058, 0.62, 10), glow_mat, Vector3(0.0, 0.02, 0.56), Vector3(90.0, 0.0, 0.0), hit_meshes)
			_add_mesh(lc, _cyl(0.082, 0.082, 0.14, 10), trim_mat, Vector3(0.0, 0.02, 0.80), Vector3(90.0, 0.0, 0.0), hit_meshes)
			right_arm.rotation_degrees = Vector3(-24.0, -10.0, 4.0)
			left_arm.rotation_degrees = Vector3(-32.0, 18.0, -4.0)

	return {
		"joints": {
			"pelvis": pelvis,
			"torso": torso,
			"head": head,
			"left_arm": left_arm,
			"right_arm": right_arm,
			"left_leg": left_leg,
			"right_leg": right_leg,
			"cape": cape_pivot,
			"pelvis_base_y": 0.86
		},
		"height": 2.04 * scale_mult,
		"aura_col": aura_col,
		"aura_energy": aura_energy
	}


# ---------- 2. Orks (Boy, Loota, Nob, Warboss Grimjaw) ----------

static func _build_ork_3d(parent: Node3D, id: String, hit_meshes: Array) -> Dictionary:
	var scale_mult: float = 1.0
	var skin_col: Color = Color(0.22, 0.34, 0.14)
	var armor_col: Color = Color(0.20, 0.19, 0.18)
	var pants_col: Color = Color(0.16, 0.12, 0.09)
	var accent_col: Color = Color(0.58, 0.44, 0.18)
	var glow_col: Color = Color(0.88, 0.32, 0.12)
	var is_boss: bool = (id == "ork_warboss")
	var aura_energy: float = 0.0

	match id:
		"ork_loota":
			scale_mult = 1.06
			armor_col = Color(0.16, 0.25, 0.36) # Weathered Deathskulls scrap
			accent_col = Color(0.66, 0.54, 0.22)
			glow_col = Color(0.20, 0.78, 0.88)
			aura_energy = 0.16
		"ork_nob":
			scale_mult = 1.15
			skin_col = Color(0.19, 0.31, 0.12)
			armor_col = Color(0.18, 0.19, 0.20)
			accent_col = Color(0.68, 0.50, 0.18)
		"ork_warboss":
			scale_mult = 1.44
			skin_col = Color(0.17, 0.28, 0.11)
			armor_col = Color(0.38, 0.09, 0.08) # Grimdark Evil Sunz rusted crimson mega-armor
			accent_col = Color(0.46, 0.42, 0.36) # Weathered scrap steel (NO bright orange carrot shoota!)
			glow_col = Color(0.92, 0.32, 0.12)
			aura_energy = 0.42

	var skin_mat: StandardMaterial3D = _make_organic_mat(skin_col, 0.88)
	var pants_mat: StandardMaterial3D = _make_cloth_mat(pants_col)
	var armor_mat: StandardMaterial3D = _make_ceramite_mat(armor_col, 0.22, 0.74)
	var metal_mat: StandardMaterial3D = _make_metal_mat(Color(0.22, 0.21, 0.20), 0.65, 0.54)
	var accent_mat: StandardMaterial3D = _make_metal_mat(accent_col, 0.58, 0.48)
	var bone_mat: StandardMaterial3D = _make_organic_mat(Color(0.66, 0.59, 0.44), 0.84)
	var glow_mat: StandardMaterial3D = _make_emissive_mat(glow_col, 1.55)
	var eye_mat: StandardMaterial3D = _make_emissive_mat(Color(0.96, 0.20, 0.12), 2.0)

	var rig: Node3D = Node3D.new()
	rig.scale = Vector3.ONE * scale_mult
	parent.add_child(rig)

	var pelvis: Node3D = Node3D.new()
	pelvis.position = Vector3(0.0, 0.78, 0.0)
	rig.add_child(pelvis)

	var left_leg: Node3D = Node3D.new()
	left_leg.position = Vector3(-0.22, 0.0, 0.0)
	pelvis.add_child(left_leg)
	var right_leg: Node3D = Node3D.new()
	right_leg.position = Vector3(0.22, 0.0, 0.0)
	pelvis.add_child(right_leg)

	var ork_leg_m: ArrayMesh = MeshSculptor.loft_profile([
		{"y": -0.68, "rx": 0.135, "rz": 0.165},
		{"y": -0.34, "rx": 0.155, "rz": 0.155},
		{"y": 0.0, "rx": 0.165, "rz": 0.165}
	], 10, true, true, "ork_leg_v2")
	for lp: Node3D in [left_leg, right_leg]:
		_add_mesh(lp, ork_leg_m, armor_mat if is_boss else pants_mat, Vector3.ZERO, Vector3.ZERO, hit_meshes)
		_add_mesh(lp, MeshSculptor.make_beveled_box(Vector3(0.26, 0.16, 0.38), 0.03), metal_mat, Vector3(0.0, -0.70, 0.06), Vector3.ZERO, hit_meshes)
		# Kneepad plate
		_add_mesh(lp, MeshSculptor.make_beveled_box(Vector3(0.18, 0.16, 0.08), 0.02), metal_mat, Vector3(0.0, -0.34, 0.14), Vector3.ZERO, hit_meshes)

	# Heavy hunched brutal torso
	var torso: Node3D = Node3D.new()
	torso.position = Vector3(0.0, 0.06, 0.0)
	pelvis.add_child(torso)
	var chest_m: ArrayMesh = MeshSculptor.loft_profile([
		{"y": 0.0, "rx": 0.25, "rz": 0.20},
		{"y": 0.24, "rx": 0.36, "rz": 0.26, "oz": 0.05},
		{"y": 0.50, "rx": 0.42, "rz": 0.30, "oz": 0.10},
		{"y": 0.62, "rx": 0.30, "rz": 0.24, "oz": 0.12}
	], 12, true, true, "ork_torso")
	_add_mesh(torso, chest_m, armor_mat, Vector3.ZERO, Vector3.ZERO, hit_meshes)
	# Belt + skull buckle
	_add_mesh(pelvis, MeshSculptor.make_beveled_box(Vector3(0.56, 0.15, 0.38), 0.03), metal_mat, Vector3(0.0, 0.02, 0.02), Vector3.ZERO, hit_meshes)
	_add_mesh(pelvis, _sphere(0.08, 8), bone_mat, Vector3(0.0, 0.02, 0.22), Vector3.ZERO, hit_meshes)

	# Warboss Trophy Skull Bosspole Rack!
	if is_boss or id == "ork_nob":
		for sx: float in [-0.28, 0.28]:
			_add_mesh(torso, _cyl(0.028, 0.036, 0.78 if is_boss else 0.50, 6), metal_mat, Vector3(sx, 0.76, -0.18), Vector3(-12.0, 0.0, sx * 22.0), hit_meshes)
			_add_mesh(torso, _sphere(0.095, 8), bone_mat, Vector3(sx * 1.12, 1.08 if is_boss else 0.92, -0.24), Vector3.ZERO, hit_meshes)
		if is_boss:
			_add_mesh(torso, _box(0.70, 0.08, 0.08), metal_mat, Vector3(0.0, 0.96, -0.22), Vector3.ZERO, hit_meshes)
			_add_mesh(torso, _sphere(0.11, 8), bone_mat, Vector3(0.0, 1.08, -0.22), Vector3.ZERO, hit_meshes)

	# Hunched Forward Head with iron jaw & tusks
	var head: Node3D = Node3D.new()
	head.position = Vector3(0.0, 0.58, 0.22)
	torso.add_child(head)
	_add_mesh(head, _sphere(0.19, 10), skin_mat, Vector3(0.0, 0.06, 0.0), Vector3.ZERO, hit_meshes, Vector3(1.06, 0.92, 1.12))
	_add_mesh(head, _box(0.28, 0.11, 0.22), metal_mat, Vector3(0.0, -0.05, 0.08), Vector3.ZERO, hit_meshes) # iron jawplate
	for tx: float in [-0.09, 0.09]:
		_add_mesh(head, _cyl(0.008, 0.026, 0.12, 6), bone_mat, Vector3(tx, 0.02, 0.20), Vector3(-24.0, 0.0, tx * 80.0), hit_meshes) # lower tusks
		_add_mesh(head, _box(0.055, 0.030, 0.04), eye_mat if id != "ork_loota" else accent_mat, Vector3(tx * 0.72, 0.11, 0.18), Vector3.ZERO, hit_meshes)
	if id == "ork_nob" or is_boss:
		_add_mesh(head, _cyl(0.18, 0.21, 0.16, 8), armor_mat, Vector3(0.0, 0.16, -0.02), Vector3.ZERO, hit_meshes)
		for hx: float in [-1.0, 1.0]:
			_add_mesh(head, _cyl(0.012, 0.045, 0.26, 6), bone_mat, Vector3(hx * 0.20, 0.24, 0.0), Vector3(12.0, 0.0, -hx * 48.0), hit_meshes)

	# Massive Muscular Arms + Spiked Scrap Pauldrons
	var left_arm: Node3D = Node3D.new()
	left_arm.position = Vector3(-0.46, 0.44, 0.08)
	torso.add_child(left_arm)
	var right_arm: Node3D = Node3D.new()
	right_arm.position = Vector3(0.46, 0.44, 0.08)
	torso.add_child(right_arm)

	var o_pauldron: ArrayMesh = MeshSculptor.make_pauldron(0.24, 2.2, 0.34, 10)
	var o_arm: ArrayMesh = MeshSculptor.loft_profile([{"y": -0.52, "rx": 0.125, "rz": 0.130}, {"y": -0.22, "rx": 0.135, "rz": 0.140}, {"y": 0.0, "rx": 0.125, "rz": 0.125}], 10, true, true, "ork_arm")
	for pair: Array in [[left_arm, -1.0], [right_arm, 1.0]]:
		var arm: Node3D = pair[0] as Node3D
		var s: float = float(pair[1])
		_add_mesh(arm, o_pauldron, armor_mat, Vector3(s * 0.04, 0.05, 0.0), Vector3(0.0, 0.0, -s * 24.0), hit_meshes)
		for sp_z: float in [-0.09, 0.09]:
			_add_mesh(arm, _cyl(0.008, 0.036, 0.18, 6), metal_mat, Vector3(s * 0.14, 0.26, sp_z), Vector3(0.0, 0.0, -s * 26.0), hit_meshes)
		_add_mesh(arm, o_arm, skin_mat, Vector3(0.0, 0.0, 0.04), Vector3(-20.0, 0.0, 0.0), hit_meshes)

	if id == "ork_boy":
		var choppa: ArrayMesh = MeshSculptor.make_blade(0.92, 0.22, 0.05, 0.20)
		_add_mesh(right_arm, choppa, metal_mat, Vector3(0.04, -0.46, 0.30), Vector3(48.0, 0.0, -8.0), hit_meshes)
		_add_mesh(left_arm, MeshSculptor.make_beveled_box(Vector3(0.14, 0.16, 0.42), 0.025), metal_mat, Vector3(-0.02, -0.46, 0.32), Vector3.ZERO, hit_meshes)
	elif id == "ork_loota":
		var deff: Node3D = Node3D.new()
		deff.position = Vector3(-0.10, -0.44, 0.46)
		right_arm.add_child(deff)
		_add_mesh(deff, MeshSculptor.make_beveled_box(Vector3(0.24, 0.26, 0.98), 0.03), metal_mat, Vector3.ZERO, Vector3.ZERO, hit_meshes)
		_add_mesh(deff, _cyl(0.08, 0.08, 0.36, 10), glow_mat, Vector3(0.0, 0.0, 0.56), Vector3(90.0, 0.0, 0.0), hit_meshes)
		_add_mesh(torso, _box(0.46, 0.46, 0.24), armor_mat, Vector3(0.0, 0.36, -0.32), Vector3.ZERO, hit_meshes)
		right_arm.rotation_degrees = Vector3(-22.0, -14.0, 4.0)
		left_arm.rotation_degrees = Vector3(-30.0, 22.0, -4.0)
	else:
		# Ork Nob & Warboss: Multi-barrel rotary Shoota + huge 3-prong Power Klaw!
		var shoota: Node3D = Node3D.new()
		shoota.position = Vector3(0.04, -0.44, 0.46)
		right_arm.add_child(shoota)
		_add_mesh(shoota, MeshSculptor.make_beveled_box(Vector3(0.24, 0.24, 0.88), 0.03), accent_mat if is_boss else metal_mat, Vector3.ZERO, Vector3.ZERO, hit_meshes)
		var bar_cnt: int = 4 if is_boss else 2
		for bi: int in range(bar_cnt):
			var ba: float = float(bi) * (TAU / float(bar_cnt))
			_add_mesh(shoota, _cyl(0.034, 0.034, 0.42, 8), metal_mat, Vector3(cos(ba) * 0.055, sin(ba) * 0.055, 0.56), Vector3(90.0, 0.0, 0.0), hit_meshes)
		# Power Klaw left arm (dark riveted steel pincers instead of glowing orange carrot!)
		var klaw: Node3D = Node3D.new()
		klaw.position = Vector3(-0.04, -0.46, 0.24)
		left_arm.add_child(klaw)
		_add_mesh(klaw, MeshSculptor.make_beveled_box(Vector3(0.28, 0.28, 0.38), 0.03), armor_mat, Vector3.ZERO, Vector3.ZERO, hit_meshes)
		var prong_m: ArrayMesh = MeshSculptor.make_blade(0.46, 0.095, 0.055, 0.30)
		for py: float in [-0.10, 0.10]:
			_add_mesh(klaw, prong_m, metal_mat, Vector3(0.0, py, 0.22), Vector3(84.0 if py < 0 else 96.0, 0.0, 0.0), hit_meshes)
		if is_boss:
			_add_mesh(klaw, _box(0.10, 0.08, 0.18), glow_mat, Vector3(0.0, 0.0, 0.18), Vector3.ZERO, hit_meshes)
		right_arm.rotation_degrees = Vector3(-16.0, -6.0, 10.0)
		left_arm.rotation_degrees = Vector3(-22.0, 8.0, -10.0)

	return {
		"joints": {
			"pelvis": pelvis,
			"torso": torso,
			"head": head,
			"left_arm": left_arm,
			"right_arm": right_arm,
			"left_leg": left_leg,
			"right_leg": right_leg,
			"cape": null,
			"pelvis_base_y": 0.78
		},
		"height": 1.88 * scale_mult,
		"aura_col": glow_col,
		"aura_energy": aura_energy
	}


# ---------- 3. Xenos Cultist ----------

static func _build_cultist_3d(parent: Node3D, hit_meshes: Array) -> Dictionary:
	var robe_mat: StandardMaterial3D = _make_cloth_mat(Color(0.38, 0.12, 0.18))
	var mask_mat: StandardMaterial3D = _make_organic_mat(Color(0.76, 0.72, 0.62), 0.68)
	var metal_mat: StandardMaterial3D = _make_metal_mat(Color(0.26, 0.26, 0.28), 0.76, 0.44)
	var eye_mat: StandardMaterial3D = _make_emissive_mat(Color(0.42, 1.0, 0.44), 3.6)

	var pelvis: Node3D = Node3D.new()
	pelvis.position = Vector3(0.0, 0.78, 0.0)
	parent.add_child(pelvis)

	# Draped tattered robe skirt
	var skirt: ArrayMesh = MeshSculptor.loft_profile([
		{"y": -0.78, "rx": 0.34, "rz": 0.30},
		{"y": -0.34, "rx": 0.24, "rz": 0.22},
		{"y": 0.06, "rx": 0.19, "rz": 0.17}
	], 12, true, true, "cultist_skirt")
	_add_mesh(pelvis, skirt, robe_mat, Vector3.ZERO, Vector3.ZERO, hit_meshes)

	var torso: Node3D = Node3D.new()
	torso.position = Vector3(0.0, 0.06, 0.0)
	pelvis.add_child(torso)
	_add_mesh(torso, MeshSculptor.loft_profile([{"y": 0.0, "rx": 0.19, "rz": 0.15}, {"y": 0.46, "rx": 0.24, "rz": 0.19}], 10, true, true, "cultist_torso"), robe_mat, Vector3.ZERO, Vector3.ZERO, hit_meshes)

	var head: Node3D = Node3D.new()
	head.position = Vector3(0.0, 0.50, 0.06)
	torso.add_child(head)
	_add_mesh(head, _sphere(0.14, 10), mask_mat, Vector3(0.0, 0.12, 0.02), Vector3.ZERO, hit_meshes)
	_add_mesh(head, MeshSculptor.make_pauldron(0.18, 2.7, 0.34, 10), robe_mat, Vector3(0.0, 0.13, -0.02), Vector3.ZERO, hit_meshes)
	for ex: float in [-0.05, 0.05]:
		_add_mesh(head, _sphere(0.028, 6), eye_mat, Vector3(ex, 0.14, 0.145), Vector3.ZERO, hit_meshes)

	var left_arm: Node3D = Node3D.new()
	left_arm.position = Vector3(-0.26, 0.36, 0.04)
	torso.add_child(left_arm)
	var right_arm: Node3D = Node3D.new()
	right_arm.position = Vector3(0.26, 0.36, 0.04)
	torso.add_child(right_arm)
	_add_mesh(left_arm, _cyl(0.06, 0.07, 0.42, 8), robe_mat, Vector3(0.0, -0.20, 0.08), Vector3(-28.0, 0.0, 0.0), hit_meshes)
	_add_mesh(right_arm, _cyl(0.06, 0.07, 0.42, 8), robe_mat, Vector3(0.0, -0.20, 0.08), Vector3(-28.0, 0.0, 0.0), hit_meshes)
	_add_mesh(right_arm, MeshSculptor.make_beveled_box(Vector3(0.08, 0.10, 0.78), 0.015), metal_mat, Vector3(-0.08, -0.34, 0.42), Vector3.ZERO, hit_meshes)
	right_arm.rotation_degrees = Vector3(-18.0, -12.0, 0.0)
	left_arm.rotation_degrees = Vector3(-26.0, 22.0, 0.0)

	return {
		"joints": {
			"pelvis": pelvis,
			"torso": torso,
			"head": head,
			"left_arm": left_arm,
			"right_arm": right_arm,
			"left_leg": null,
			"right_leg": null,
			"cape": null,
			"pelvis_base_y": 0.78
		},
		"height": 1.72,
		"aura_col": Color(0.42, 1.0, 0.44),
		"aura_energy": 0.0
	}


# ---------- 4. 4-Armed Tyranids (Genestealer & Broodlord Patriarch) ----------

static func _build_tyranid_3d(parent: Node3D, is_boss: bool, hit_meshes: Array) -> Dictionary:
	var scale_mult: float = 1.45 if is_boss else 1.0
	var chitin_col: Color = Color(0.18, 0.08, 0.28) if is_boss else Color(0.14, 0.11, 0.26)
	var flesh_col: Color = Color(0.29, 0.18, 0.36) if is_boss else Color(0.23, 0.19, 0.34)
	var claw_col: Color = Color(0.56, 0.13, 0.17)
	var glow_col: Color = Color(0.26, 0.84, 0.42) if is_boss else Color(0.82, 0.22, 0.56)

	var chitin_mat: StandardMaterial3D = _make_organic_mat(chitin_col, 0.46, 0.32)
	var flesh_mat: StandardMaterial3D = _make_organic_mat(flesh_col, 0.80)
	var claw_mat: StandardMaterial3D = _make_organic_mat(claw_col, 0.48, 0.25)
	var glow_mat: StandardMaterial3D = _make_emissive_mat(glow_col, 1.45)

	var rig: Node3D = Node3D.new()
	rig.scale = Vector3.ONE * scale_mult
	parent.add_child(rig)

	var pelvis: Node3D = Node3D.new()
	pelvis.position = Vector3(0.0, 0.80, -0.06)
	rig.add_child(pelvis)

	# Crouched digitigrade alien hind legs
	var left_leg: Node3D = Node3D.new()
	left_leg.position = Vector3(-0.22, 0.0, 0.0)
	pelvis.add_child(left_leg)
	var right_leg: Node3D = Node3D.new()
	right_leg.position = Vector3(0.22, 0.0, 0.0)
	pelvis.add_child(right_leg)
	for lp: Node3D in [left_leg, right_leg]:
		_add_mesh(lp, _cyl(0.11, 0.08, 0.44, 8), flesh_mat, Vector3(0.0, -0.18, 0.10), Vector3(-28.0, 0.0, 0.0), hit_meshes)
		_add_mesh(lp, _cyl(0.08, 0.06, 0.48, 8), chitin_mat, Vector3(0.0, -0.52, -0.02), Vector3(24.0, 0.0, 0.0), hit_meshes)
		_add_mesh(lp, MeshSculptor.make_blade(0.32, 0.11, 0.06, 0.4), claw_mat, Vector3(0.0, -0.76, 0.12), Vector3(92.0, 0.0, 0.0), hit_meshes)

	# Segmented curved alien tail
	_add_mesh(pelvis, MeshSculptor.loft_profile([
		{"y": 0.0, "rx": 0.16, "rz": 0.14},
		{"y": 0.28, "rx": 0.11, "rz": 0.10, "oz": -0.26},
		{"y": 0.56, "rx": 0.06, "rz": 0.06, "oz": -0.52},
		{"y": 0.78, "rx": 0.02, "rz": 0.02, "oz": -0.68}
	], 8, true, true, "nid_tail"), chitin_mat, Vector3(0.0, -0.08, -0.14), Vector3(-68.0, 0.0, 0.0), hit_meshes)

	# Hunched predatory ribbed torso
	var torso: Node3D = Node3D.new()
	torso.position = Vector3(0.0, 0.08, 0.06)
	torso.rotation_degrees = Vector3(24.0, 0.0, 0.0)
	pelvis.add_child(torso)
	_add_mesh(torso, MeshSculptor.loft_profile([
		{"y": 0.0, "rx": 0.18, "rz": 0.16},
		{"y": 0.28, "rx": 0.28, "rz": 0.24, "oz": 0.06},
		{"y": 0.56, "rx": 0.34, "rz": 0.28, "oz": 0.12}
	], 10, true, true, "nid_torso"), flesh_mat, Vector3.ZERO, Vector3.ZERO, hit_meshes)
	# Dorsal chitin carapace plates + spine spikes
	for i: int in range(3):
		_add_mesh(torso, MeshSculptor.make_pauldron(0.24, 2.0, 0.24, 10), chitin_mat, Vector3(0.0, 0.18 + float(i) * 0.16, -0.08 + float(i) * 0.05), Vector3(-42.0, 0.0, 0.0), hit_meshes)
		if is_boss:
			_add_mesh(torso, _cyl(0.012, 0.048, 0.34, 6), claw_mat, Vector3(0.0, 0.26 + float(i) * 0.18, -0.22 + float(i) * 0.06), Vector3(-38.0, 0.0, 0.0), hit_meshes)

	# Elongated domed Tyranid cranium!
	var head: Node3D = Node3D.new()
	head.position = Vector3(0.0, 0.58, 0.24)
	torso.add_child(head)
	_add_mesh(head, MeshSculptor.loft_profile([
		{"y": 0.0, "rx": 0.14, "rz": 0.16},
		{"y": 0.14, "rx": 0.18, "rz": 0.26, "oz": 0.04},
		{"y": 0.26, "rx": 0.14, "rz": 0.34, "oz": -0.10}
	], 12, true, true, "nid_skull"), chitin_mat, Vector3(0.0, 0.0, 0.08), Vector3(-16.0, 0.0, 0.0), hit_meshes)
	if is_boss:
		# Glowing bioluminescent psychic brain-crest on Broodlord
		_add_mesh(head, _sphere(0.18, 10), glow_mat, Vector3(0.0, 0.24, -0.04), Vector3.ZERO, hit_meshes, Vector3(0.85, 0.65, 1.35))
	for ex: float in [-0.11, 0.11]:
		_add_mesh(head, _sphere(0.036, 8), glow_mat, Vector3(ex, 0.10, 0.26), Vector3.ZERO, hit_meshes)

	# 4 Jointed Scything Talon Arms!
	var left_arm: Node3D = Node3D.new()
	left_arm.position = Vector3(-0.34, 0.48, 0.12)
	torso.add_child(left_arm)
	var right_arm: Node3D = Node3D.new()
	right_arm.position = Vector3(0.34, 0.48, 0.12)
	torso.add_child(right_arm)

	var talon_m: ArrayMesh = MeshSculptor.make_blade(0.76 if is_boss else 0.62, 0.11, 0.045, 0.45)
	for pair_a: Array in [[left_arm, -1.0], [right_arm, 1.0]]:
		var arm: Node3D = pair_a[0] as Node3D
		var s: float = float(pair_a[1])
		# Upper scything talon pair
		_add_mesh(arm, _cyl(0.075, 0.055, 0.38, 8), flesh_mat, Vector3(s * 0.08, 0.06, 0.16), Vector3(-62.0, s * 16.0, -s * 24.0), hit_meshes)
		_add_mesh(arm, talon_m, claw_mat, Vector3(s * 0.18, 0.16, 0.34), Vector3(114.0, -s * 12.0, 0.0), hit_meshes)
		# Lower rending claw pair (attached to torso)
		_add_mesh(torso, _cyl(0.062, 0.048, 0.32, 8), flesh_mat, Vector3(s * 0.28, 0.24, 0.22), Vector3(-56.0, s * 8.0, 0.0), hit_meshes)
		_add_mesh(torso, talon_m, claw_mat, Vector3(s * 0.30, 0.10, 0.40), Vector3(88.0, 0.0, 0.0), hit_meshes, Vector3(0.78, 0.72, 0.78))

	return {
		"joints": {
			"pelvis": pelvis,
			"torso": torso,
			"head": head,
			"left_arm": left_arm,
			"right_arm": right_arm,
			"left_leg": left_leg,
			"right_leg": right_leg,
			"cape": null,
			"pelvis_base_y": 0.80
		},
		"height": 1.88 * scale_mult,
		"aura_col": glow_col,
		"aura_energy": 0.42 if is_boss else 0.0
	}


# ---------- Shared Tabletop Base & Custom GLB Helpers ----------

static func _build_tabletop_base(radius: float, is_hero: bool, is_boss: bool, accent_col: Color) -> Node3D:
	var g: Node3D = Node3D.new()
	g.name = "TabletopBase"

	var sh_mesh: MeshInstance3D = MeshInstance3D.new()
	var sh_quad: PlaneMesh = PlaneMesh.new()
	sh_quad.size = Vector2(radius * 2.65, radius * 2.65)
	sh_mesh.mesh = sh_quad
	sh_mesh.position = Vector3(0.0, 0.014, 0.0)
	var sh_mat: StandardMaterial3D = StandardMaterial3D.new()
	sh_mat.albedo_texture = _get_contact_shadow_texture()
	sh_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	sh_mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	sh_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	sh_mesh.material_override = sh_mat
	g.add_child(sh_mesh)

	var disc: MeshInstance3D = MeshInstance3D.new()
	var cyl: CylinderMesh = CylinderMesh.new()
	cyl.top_radius = radius * 0.90
	cyl.bottom_radius = radius
	cyl.height = BASE_HEIGHT
	cyl.radial_segments = 28
	disc.mesh = cyl
	disc.position = Vector3(0.0, BASE_HEIGHT * 0.5, 0.0)
	var d_mat: StandardMaterial3D = StandardMaterial3D.new()
	d_mat.albedo_color = Color(0.08, 0.09, 0.10)
	d_mat.metallic = 0.18
	d_mat.roughness = 0.80
	disc.material_override = d_mat
	g.add_child(disc)

	var rim: MeshInstance3D = MeshInstance3D.new()
	var torus: TorusMesh = TorusMesh.new()
	torus.inner_radius = radius * 0.88
	torus.outer_radius = radius * 0.95
	torus.rings = 28
	torus.ring_segments = 10
	rim.mesh = torus
	rim.position = Vector3(0.0, BASE_HEIGHT - 0.015, 0.0)
	var r_mat: StandardMaterial3D = StandardMaterial3D.new()
	if is_boss:
		r_mat.albedo_color = Color(0.72, 0.18, 0.14)
		r_mat.metallic = 0.78
		r_mat.roughness = 0.34
		r_mat.emission_enabled = true
		r_mat.emission = Color(0.84, 0.16, 0.12)
		r_mat.emission_energy_multiplier = 0.45
	elif is_hero:
		r_mat.albedo_color = Color(0.74, 0.58, 0.24)
		r_mat.metallic = 0.84
		r_mat.roughness = 0.34
	else:
		r_mat.albedo_color = Color(0.42, 0.16, 0.15)
		r_mat.metallic = 0.62
		r_mat.roughness = 0.48
	rim.material_override = r_mat
	g.add_child(rim)

	if is_boss:
		var deck_ring: MeshInstance3D = MeshInstance3D.new()
		var dr_torus: TorusMesh = TorusMesh.new()
		dr_torus.inner_radius = radius * 0.70
		dr_torus.outer_radius = radius * 0.74
		dr_torus.rings = 28
		dr_torus.ring_segments = 8
		deck_ring.mesh = dr_torus
		deck_ring.position = Vector3(0.0, BASE_HEIGHT + 0.004, 0.0)
		var dr_mat: StandardMaterial3D = StandardMaterial3D.new()
		dr_mat.albedo_color = accent_col
		dr_mat.emission_enabled = true
		dr_mat.emission = accent_col
		dr_mat.emission_energy_multiplier = 0.72
		deck_ring.material_override = dr_mat
		g.add_child(deck_ring)

	# Thin crisp tabletop faction ground ring (always visible for instant unit clarity)
	var base_halo: MeshInstance3D = MeshInstance3D.new()
	var bh_torus: TorusMesh = TorusMesh.new()
	bh_torus.inner_radius = radius * 1.01
	bh_torus.outer_radius = radius * 1.06
	bh_torus.rings = 32
	bh_torus.ring_segments = 6
	base_halo.mesh = bh_torus
	base_halo.position = Vector3(0.0, 0.045, 0.0)
	var bh_mat: StandardMaterial3D = StandardMaterial3D.new()
	var bh_col: Color = Color(0.56, 0.94, 1.0, 0.70) if is_hero else (Color(1.0, 0.24, 0.18, 0.74) if is_boss else Color(0.55, 0.88, 0.16, 0.68))
	bh_mat.albedo_color = bh_col
	bh_mat.emission_enabled = true
	bh_mat.emission = Color(bh_col.r, bh_col.g, bh_col.b)
	bh_mat.emission_energy_multiplier = 1.25
	bh_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	bh_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	base_halo.material_override = bh_mat
	base_halo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	g.add_child(base_halo)

	return g


static func _build_select_ring(radius: float, is_hero: bool, is_boss: bool) -> MeshInstance3D:
	# Chaos Gate dual-ring compass reticle with 4 cardinal ticks
	var ring: MeshInstance3D = MeshInstance3D.new()
	ring.name = "SelectRing"
	var torus: TorusMesh = TorusMesh.new()
	torus.inner_radius = radius * 1.09
	torus.outer_radius = radius * 1.17
	torus.rings = 36
	torus.ring_segments = 8
	ring.mesh = torus
	ring.position = Vector3(0.0, 0.075, 0.0)
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	var col: Color = Color(0.46, 0.95, 1.0) if is_hero else (Color(1.0, 0.22, 0.18) if is_boss else Color(0.92, 0.24, 0.20))
	mat.albedo_color = col
	mat.emission_enabled = true
	mat.emission = col
	mat.emission_energy_multiplier = 1.85
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ring.material_override = mat
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	var outer: MeshInstance3D = MeshInstance3D.new()
	var o_torus: TorusMesh = TorusMesh.new()
	o_torus.inner_radius = radius * 1.26
	o_torus.outer_radius = radius * 1.30
	o_torus.rings = 36
	o_torus.ring_segments = 6
	outer.mesh = o_torus
	outer.material_override = mat
	outer.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ring.add_child(outer)

	var tick_mesh: BoxMesh = BoxMesh.new()
	tick_mesh.size = Vector3(0.075, 0.025, 0.22)
	for i: int in range(4):
		var ang: float = float(i) * (PI * 0.5)
		var tick: MeshInstance3D = MeshInstance3D.new()
		tick.mesh = tick_mesh
		tick.material_override = mat
		var tr: float = radius * 1.29
		tick.position = Vector3(sin(ang) * tr, 0.005, cos(ang) * tr)
		tick.rotation.y = ang
		tick.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		ring.add_child(tick)

	ring.visible = false
	return ring


static func _get_unit_aura_info(unit_id: String, is_boss: bool, fallback_col: Color) -> Dictionary:
	var aura_col: Color = fallback_col
	var aura_energy: float = 0.0
	match unit_id:
		"azrael_varro":
			aura_col = Color(0.95, 0.72, 0.28)
			aura_energy = 0.12
		"iolan":
			aura_col = Color(0.18, 0.84, 0.96)
			aura_energy = 0.34
		"marek":
			aura_col = Color(0.20, 0.86, 0.46)
			aura_energy = 0.26
		"rusk":
			aura_col = Color(0.62, 0.34, 0.96)
			aura_energy = 0.22
		"soren":
			aura_col = Color(0.96, 0.66, 0.24)
			aura_energy = 0.16
		"galen":
			aura_col = Color(0.28, 0.80, 0.98)
			aura_energy = 0.32
		"heretic_astartes":
			aura_col = Color(0.92, 0.30, 0.12)
			aura_energy = 0.18
		"chaos_havoc":
			aura_col = Color(0.92, 0.24, 0.72)
			aura_energy = 0.22
		"fallen_lord":
			aura_col = Color(0.90, 0.18, 0.84)
			aura_energy = 0.36
		"ork_loota":
			aura_col = Color(0.20, 0.78, 0.88)
			aura_energy = 0.16
		"ork_warboss":
			aura_col = Color(0.92, 0.32, 0.12)
			aura_energy = 0.32
		"broodlord":
			aura_col = Color(0.26, 0.84, 0.42)
			aura_energy = 0.34
		_:
			if is_boss:
				aura_energy = 0.40
	return {"aura_col": aura_col, "aura_energy": aura_energy}


static func _get_relative_xform(node: Node3D, root: Node3D) -> Transform3D:
	var xf: Transform3D = Transform3D.IDENTITY
	var cur: Node = node
	while cur != null and cur != root:
		if cur is Node3D:
			xf = (cur as Node3D).transform * xf
		cur = cur.get_parent()
	return xf


static func _normalize_custom_model(model: Node3D, target_h: float, hit_meshes: Array) -> void:
	var full_aabb: AABB = AABB()
	var body_aabb: AABB = AABB()
	var has_any: bool = false
	var has_body: bool = false
	var stack: Array[Node] = [model]
	while not stack.is_empty():
		var cur: Node = stack.pop_back()
		if cur is MeshInstance3D:
			var mi: MeshInstance3D = cur as MeshInstance3D
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			hit_meshes.append(mi)
			if mi.mesh != null:
				var rel_xf: Transform3D = _get_relative_xform(mi, model)
				var a: AABB = rel_xf * mi.mesh.get_aabb()
				if not has_any:
					full_aabb = a
					has_any = true
				else:
					full_aabb = full_aabb.merge(a)
				var n_name: String = str(mi.name)
				if not n_name.begins_with("WPN_") and not n_name.begins_with("DEC_IronHalo") and not n_name.begins_with("DEC_Crest_"):
					if not has_body:
						body_aabb = a
						has_body = true
					else:
						body_aabb = body_aabb.merge(a)
		for ch: Node in cur.get_children():
			stack.append(ch)
	if has_any and full_aabb.size.y > 0.001:
		var ref_h: float = body_aabb.size.y if (has_body and body_aabb.size.y > 0.5) else full_aabb.size.y
		var s: float = target_h / ref_h
		model.scale = Vector3.ONE * s
		model.position = Vector3(0.0, -full_aabb.position.y * s, 0.0)


static func _find_animation_player(root: Node) -> AnimationPlayer:
	if root is AnimationPlayer:
		return root as AnimationPlayer
	for c: Node in root.get_children():
		var found: AnimationPlayer = _find_animation_player(c)
		if found != null:
			return found
	return null


static func _build_anim_map(ap: AnimationPlayer) -> Dictionary:
	var out: Dictionary = {}
	var clips: Array[String] = []
	for clip_var: Variant in ap.get_animation_list():
		clips.append(str(clip_var))
	var literal_attack: String = ""
	var substr_attack: String = ""

	# Pass 1: exact name matches (case-insensitive)
	for name_str: String in clips:
		var low: String = name_str.to_lower()
		if low == "shoot" and not out.has("shoot"):
			out["shoot"] = name_str
		elif low == "melee" and not out.has("melee"):
			out["melee"] = name_str
		elif low == "cast" and not out.has("cast"):
			out["cast"] = name_str
		elif low == "idle" and not out.has("idle"):
			out["idle"] = name_str
		elif low == "idle_combat" and not out.has("idle_combat"):
			out["idle_combat"] = name_str
		elif low == "overwatch" and not out.has("overwatch"):
			out["overwatch"] = name_str
		elif low == "reload" and not out.has("reload"):
			out["reload"] = name_str
		elif low == "victory" and not out.has("victory"):
			out["victory"] = name_str
		elif low == "land" and not out.has("land"):
			out["land"] = name_str
		elif low == "melee_alt" and not out.has("melee_alt"):
			out["melee_alt"] = name_str
		elif low == "death_fall" and not out.has("death_fall"):
			out["death_fall"] = name_str
		elif low == "walk" and not out.has("walk"):
			out["walk"] = name_str
		elif low == "run" and not out.has("run"):
			out["run"] = name_str
		elif low == "stun" and not out.has("stun"):
			out["stun"] = name_str
		elif low == "execute" and not out.has("execute"):
			out["execute"] = name_str
		elif (low == "hit" or low == "damage") and not out.has("hit"):
			out["hit"] = name_str
		elif (low == "death" or low == "die") and not out.has("death"):
			out["death"] = name_str
		elif low == "attack" and literal_attack.is_empty():
			literal_attack = name_str

	# Pass 2: substring matches with priority shoot/melee/cast before attack
	for name_str: String in clips:
		var low: String = name_str.to_lower()
		if not out.has("shoot") and "shoot" in low:
			out["shoot"] = name_str
		elif not out.has("melee") and "melee" in low:
			out["melee"] = name_str
		elif not out.has("cast") and "cast" in low:
			out["cast"] = name_str
		elif not out.has("idle") and "idle" in low:
			out["idle"] = name_str
		elif not out.has("idle_combat") and "idle_combat" in low:
			out["idle_combat"] = name_str
		elif not out.has("overwatch") and "overwatch" in low:
			out["overwatch"] = name_str
		elif not out.has("reload") and "reload" in low:
			out["reload"] = name_str
		elif not out.has("victory") and "victory" in low:
			out["victory"] = name_str
		elif not out.has("land") and "land" in low:
			out["land"] = name_str
		elif not out.has("melee_alt") and "melee_alt" in low:
			out["melee_alt"] = name_str
		elif not out.has("death_fall") and "death_fall" in low:
			out["death_fall"] = name_str
		elif not out.has("walk") and "walk" in low:
			out["walk"] = name_str
		elif not out.has("run") and "run" in low:
			out["run"] = name_str
		elif not out.has("stun") and "stun" in low:
			out["stun"] = name_str
		elif not out.has("execute") and "exec" in low:
			out["execute"] = name_str
		elif not out.has("hit") and ("hit" in low or "damage" in low):
			out["hit"] = name_str
		elif not out.has("death") and ("death" in low or "die" in low):
			out["death"] = name_str
		elif substr_attack.is_empty() and "attack" in low:
			substr_attack = name_str

	if not out.has("walk") and out.has("run"):
		out["walk"] = out["run"]

	if not out.has("melee"):
		for name_str: String in clips:
			var low: String = name_str.to_lower()
			if ("slash" in low or "punch" in low) and not ("exec" in low):
				out["melee"] = name_str
				break

	if not literal_attack.is_empty():
		out["attack"] = literal_attack
	else:
		var fallback_atk: String = str(out.get("shoot", out.get("melee", "")))
		if not fallback_atk.is_empty():
			out["attack"] = fallback_atk
		elif not substr_attack.is_empty():
			out["attack"] = substr_attack
	return out


static func _get_contact_shadow_texture() -> Texture2D:
	if _contact_shadow_tex != null:
		return _contact_shadow_tex
	var size: int = 64
	var img: Image = Image.create(size, size, false, Image.FORMAT_RGBA8)
	var half: float = float(size) * 0.5
	for y: int in range(size):
		for x: int in range(size):
			var dx: float = (float(x) + 0.5 - half) / half
			var dy: float = (float(y) + 0.5 - half) / half
			var d: float = sqrt(dx * dx + dy * dy)
			var a: float = clampf(1.0 - d, 0.0, 1.0)
			a = a * a * 0.54
			img.set_pixel(x, y, Color(0.0, 0.0, 0.0, a))
	_contact_shadow_tex = ImageTexture.create_from_image(img)
	return _contact_shadow_tex
