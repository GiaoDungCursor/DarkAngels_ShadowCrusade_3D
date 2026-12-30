class_name DioramaBuilder
extends Node3D

const TILE_SIZE: float = 2.0
const ELEV_STEP: float = 0.95
const PLINTH_BOTTOM_Y: float = -3.8
const CHASM_FLUID_Y: float = -1.15

var _pillar_nodes: Dictionary = {}
var _base_nodes: Dictionary = {}
var _objective_nodes: Dictionary = {}
var _dynamic_root: Node3D = null
var _spin_nodes: Array[Node3D] = []
var _bob_nodes: Array[Dictionary] = []
var _flicker_lights: Array[Dictionary] = []
var _hazard_shader: Shader = null
var _wall_mat: StandardMaterial3D = null
var _floor_mat: StandardMaterial3D = null
var _iron_mat: StandardMaterial3D = null
var _bridge_deck_mat: StandardMaterial3D = null
var _plinth_mat: StandardMaterial3D = null
var _gold_mat: StandardMaterial3D = null
var _sandbag_mat: StandardMaterial3D = null
var _rubble_mat: StandardMaterial3D = null
var _chitin_mat: StandardMaterial3D = null
var _obsidian_mat: StandardMaterial3D = null
var _hazard_mat: StandardMaterial3D = null
var _crimson_mat: StandardMaterial3D = null
var _ork_red_mat: StandardMaterial3D = null
var _marble_mat: StandardMaterial3D = null
var _glass_amber_mat: StandardMaterial3D = null
var _warp_glow_mat: StandardMaterial3D = null
var _bio_glow_mat: StandardMaterial3D = null
var _crater_tex: Texture2D = null
var _soft_puff_tex: Texture2D = null
var _time: float = 0.0
var _map_data: Dictionary = {}
var _current_biome: String = "ashen_landing"


func _load_tex(path: String) -> Texture2D:
	if ResourceLoader.exists(path):
		return load(path) as Texture2D
	return null


func _make_pbr_mat(prefix: String, fallback_col: Color, uv_scale: float = 0.32, metallic: float = 0.06, rough: float = 0.85, norm_scale: float = 1.35) -> StandardMaterial3D:
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	var albedo: Texture2D = _load_tex("res://assets/textures/%s_albedo.png" % prefix)
	var normal: Texture2D = _load_tex("res://assets/textures/%s_normal.png" % prefix)
	var rough_tex: Texture2D = _load_tex("res://assets/textures/%s_rough.png" % prefix)
	mat.albedo_color = Color.WHITE if albedo != null else fallback_col
	if albedo != null:
		mat.albedo_texture = albedo
	if normal != null:
		mat.normal_enabled = true
		mat.normal_texture = normal
		mat.normal_scale = norm_scale
	if rough_tex != null:
		mat.roughness_texture = rough_tex
	mat.roughness = rough
	mat.metallic = metallic
	mat.uv1_triplanar = true
	mat.uv1_scale = Vector3(uv_scale, uv_scale, uv_scale)
	return mat


static func _build_soft_puff_tex(size: int = 64) -> Texture2D:
	var img: Image = Image.create(size, size, false, Image.FORMAT_RGBA8)
	var half: float = float(size) * 0.5
	for y: int in range(size):
		for x: int in range(size):
			var dx: float = (float(x) + 0.5 - half) / half
			var dy: float = (float(y) + 0.5 - half) / half
			var d: float = clampf(sqrt(dx * dx + dy * dy), 0.0, 1.0)
			var a: float = pow(1.0 - d, 1.9)
			img.set_pixel(x, y, Color(1.0, 1.0, 1.0, a))
	return ImageTexture.create_from_image(img)


func _get_biome_prefix(biome: String) -> String:
	match biome:
		"hive_catacombs":
			return "catacomb_steel"
		"gothic_basilica":
			return "basilica_marble"
		"warp_sanctum":
			return "warp_obsidian"
		_:
			return "ash_stone"


func _get_biome_palette(biome: String) -> Dictionary:
	match biome:
		"hive_catacombs":
			# Neutral cool industrial key vs toxic emerald acid chasm glow (NO green-soup tint!)
			return {
				"sky_top": Color(0.03, 0.05, 0.07),
				"sky_horizon": Color(0.11, 0.18, 0.22),
				"sky_bottom": Color(0.02, 0.04, 0.05),
				"fog": Color(0.05, 0.09, 0.10),
				"key_color": Color(0.84, 0.90, 0.94),
				"key_energy": 1.62,
				"fill_color": Color(0.36, 0.50, 0.58),
				"ambient_fill": Color(0.18, 0.22, 0.25),
				"ambient_energy": 0.78,
				"fluid_deep": Color(0.02, 0.14, 0.04, 1.0),
				"fluid_hot": Color(0.24, 1.0, 0.36, 1.0),
				"particle_col": Color(0.45, 1.0, 0.52),
				"ground_fallback": Color(0.24, 0.28, 0.31),
				"accent": Color(0.28, 0.98, 0.44),
				"brazier_col": Color(0.95, 0.68, 0.26)
			}
		"gothic_basilica":
			return {
				"sky_top": Color(0.05, 0.06, 0.12),
				"sky_horizon": Color(0.28, 0.21, 0.17),
				"sky_bottom": Color(0.03, 0.04, 0.07),
				"fog": Color(0.08, 0.08, 0.13),
				"key_color": Color(1.0, 0.88, 0.66),
				"key_energy": 1.72,
				"fill_color": Color(0.46, 0.56, 0.80),
				"ambient_fill": Color(0.22, 0.22, 0.28),
				"ambient_energy": 0.82,
				"fluid_deep": Color(0.04, 0.04, 0.08, 1.0),
				"fluid_hot": Color(0.36, 0.44, 0.72, 1.0),
				"particle_col": Color(1.0, 0.86, 0.46),
				"ground_fallback": Color(0.56, 0.52, 0.46),
				"accent": Color(0.95, 0.78, 0.30),
				"brazier_col": Color(1.0, 0.64, 0.22)
			}
		"warp_sanctum":
			return {
				"sky_top": Color(0.05, 0.02, 0.10),
				"sky_horizon": Color(0.26, 0.08, 0.30),
				"sky_bottom": Color(0.03, 0.01, 0.06),
				"fog": Color(0.09, 0.04, 0.14),
				"key_color": Color(0.90, 0.82, 1.0),
				"key_energy": 1.65,
				"fill_color": Color(0.46, 0.50, 0.78),
				"ambient_fill": Color(0.24, 0.22, 0.34),
				"ambient_energy": 0.86,
				"fluid_deep": Color(0.14, 0.02, 0.22, 1.0),
				"fluid_hot": Color(0.96, 0.20, 0.82, 1.0),
				"particle_col": Color(0.96, 0.34, 0.90),
				"ground_fallback": Color(0.18, 0.14, 0.24),
				"accent": Color(0.96, 0.26, 0.88),
				"brazier_col": Color(0.92, 0.26, 0.96)
			}
		_: # ashen_landing
			return {
				"sky_top": Color(0.06, 0.04, 0.05),
				"sky_horizon": Color(0.38, 0.16, 0.09),
				"sky_bottom": Color(0.04, 0.02, 0.02),
				"fog": Color(0.12, 0.06, 0.05),
				"key_color": Color(1.0, 0.84, 0.60),
				"key_energy": 1.72,
				"fill_color": Color(0.50, 0.66, 0.88),
				"ambient_fill": Color(0.26, 0.25, 0.26),
				"ambient_energy": 0.88,
				"fluid_deep": Color(0.18, 0.025, 0.015, 1.0),
				"fluid_hot": Color(1.0, 0.42, 0.06, 1.0),
				"particle_col": Color(1.0, 0.58, 0.20),
				"ground_fallback": Color(0.32, 0.27, 0.24),
				"accent": Color(1.0, 0.44, 0.14),
				"brazier_col": Color(1.0, 0.48, 0.14)
			}


func build_diorama(map_data: Dictionary, tile_overrides: Dictionary) -> void:
	for c: Node in get_children():
		c.queue_free()

	_pillar_nodes.clear()
	_base_nodes.clear()
	_objective_nodes.clear()
	_spin_nodes.clear()
	_bob_nodes.clear()
	_flicker_lights.clear()
	_map_data = map_data

	var biome: String = str(map_data.get("theme", map_data.get("biome", "ashen_landing")))
	_current_biome = biome
	var pal: Dictionary = _get_biome_palette(biome)

	if ResourceLoader.exists("res://shaders/hazard_fluid.gdshader"):
		_hazard_shader = load("res://shaders/hazard_fluid.gdshader") as Shader

	_soft_puff_tex = _build_soft_puff_tex(64)

	var biome_prefix: String = _get_biome_prefix(biome)
	var floor_metallic: float = 0.30 if biome == "hive_catacombs" else (0.08 if biome == "warp_sanctum" else 0.06)
	var floor_rough: float = 0.76 if biome == "hive_catacombs" else (0.78 if biome == "warp_sanctum" else 0.85)
	_floor_mat = _make_pbr_mat(biome_prefix, pal["ground_fallback"] as Color, 0.32, floor_metallic, floor_rough, 1.35)
	_wall_mat = _make_pbr_mat("gothic_wall", Color(0.28, 0.27, 0.26), 0.34, 0.08, 0.86, 1.40)
	_bridge_deck_mat = _make_pbr_mat("catacomb_steel", Color(0.20, 0.22, 0.24), 0.44, 0.56, 0.62, 1.30)

	_iron_mat = StandardMaterial3D.new()
	_iron_mat.albedo_color = Color(0.16, 0.17, 0.19)
	_iron_mat.metallic = 0.66
	_iron_mat.roughness = 0.56

	_plinth_mat = StandardMaterial3D.new()
	_plinth_mat.albedo_color = Color(0.11, 0.12, 0.14)
	_plinth_mat.metallic = 0.24
	_plinth_mat.roughness = 0.82

	_gold_mat = StandardMaterial3D.new()
	_gold_mat.albedo_color = Color(0.68, 0.54, 0.22)
	_gold_mat.metallic = 0.84
	_gold_mat.roughness = 0.36

	_sandbag_mat = StandardMaterial3D.new()
	_sandbag_mat.albedo_color = Color(0.40, 0.36, 0.28)
	_sandbag_mat.roughness = 0.94

	_rubble_mat = StandardMaterial3D.new()
	_rubble_mat.albedo_color = Color(0.25, 0.23, 0.22)
	_rubble_mat.roughness = 0.92

	_chitin_mat = StandardMaterial3D.new()
	_chitin_mat.albedo_color = Color(0.20, 0.11, 0.28)
	_chitin_mat.metallic = 0.22
	_chitin_mat.roughness = 0.36

	_obsidian_mat = StandardMaterial3D.new()
	_obsidian_mat.albedo_color = Color(0.09, 0.08, 0.13)
	_obsidian_mat.metallic = 0.35
	_obsidian_mat.roughness = 0.28

	_hazard_mat = StandardMaterial3D.new()
	_hazard_mat.albedo_color = Color(0.76, 0.56, 0.12)
	_hazard_mat.metallic = 0.28
	_hazard_mat.roughness = 0.56

	_crimson_mat = StandardMaterial3D.new()
	_crimson_mat.albedo_color = Color(0.42, 0.08, 0.10)
	_crimson_mat.roughness = 0.94
	_crimson_mat.metallic = 0.04

	_ork_red_mat = StandardMaterial3D.new()
	_ork_red_mat.albedo_color = Color(0.38, 0.11, 0.08)
	_ork_red_mat.metallic = 0.32
	_ork_red_mat.roughness = 0.78

	_marble_mat = StandardMaterial3D.new()
	_marble_mat.albedo_color = Color(0.68, 0.64, 0.56)
	_marble_mat.metallic = 0.06
	_marble_mat.roughness = 0.58

	_glass_amber_mat = StandardMaterial3D.new()
	_glass_amber_mat.albedo_color = Color(1.0, 0.72, 0.28)
	_glass_amber_mat.emission_enabled = true
	_glass_amber_mat.emission = Color(1.0, 0.66, 0.20)
	_glass_amber_mat.emission_energy_multiplier = 1.45

	_warp_glow_mat = StandardMaterial3D.new()
	_warp_glow_mat.albedo_color = Color(0.94, 0.20, 0.84)
	_warp_glow_mat.emission_enabled = true
	_warp_glow_mat.emission = Color(0.96, 0.22, 0.88)
	_warp_glow_mat.emission_energy_multiplier = 1.85

	_bio_glow_mat = StandardMaterial3D.new()
	_bio_glow_mat.albedo_color = Color(0.24, 0.96, 0.42)
	_bio_glow_mat.emission_enabled = true
	_bio_glow_mat.emission = Color(0.28, 1.0, 0.46)
	_bio_glow_mat.emission_energy_multiplier = 2.3

	_crater_tex = _load_tex("res://assets/textures/crater_decal.png")

	_setup_environment_and_lights(pal)
	_build_plinth()
	_build_distant_ruins_backdrop(pal)
	_build_ambient_particles(pal["particle_col"] as Color)

	var fluid_mat: Material = _make_fluid_mat(pal["fluid_deep"] as Color, pal["fluid_hot"] as Color, 1.38)
	if fluid_mat is ShaderMaterial:
		(fluid_mat as ShaderMaterial).set_shader_parameter("scale", 10.0)
	var chasm_lights_spawned: int = 0

	var terrain_root: Node3D = Node3D.new()
	terrain_root.name = "Terrain"
	add_child(terrain_root)

	var river_mi: MeshInstance3D = MeshInstance3D.new()
	var river_pm: PlaneMesh = PlaneMesh.new()
	if biome == "warp_sanctum":
		river_pm.size = Vector2(54.0, 44.0)
	else:
		river_pm.size = Vector2(float(GameData.MAP_WIDTH) * TILE_SIZE - 1.6, float(GameData.MAP_HEIGHT) * TILE_SIZE - 1.6)
	river_pm.subdivide_width = 36
	river_pm.subdivide_depth = 28
	river_mi.mesh = river_pm
	river_mi.material_override = fluid_mat
	river_mi.position = Vector3(0.0, CHASM_FLUID_Y, 0.0)
	river_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	terrain_root.add_child(river_mi)

	var hazard_mat: Material = _make_fluid_mat(pal["fluid_deep"] as Color, pal["fluid_hot"] as Color, 1.25)
	if hazard_mat is ShaderMaterial:
		(hazard_mat as ShaderMaterial).set_shader_parameter("scale", 2.5)

	var props_root: Node3D = Node3D.new()
	props_root.name = "Props"
	add_child(props_root)

	_dynamic_root = Node3D.new()
	_dynamic_root.name = "DynamicProps"
	add_child(_dynamic_root)

	var box_cache: Dictionary = {}
	var brazier_count: int = 0
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = int(biome.hash()) + 42

	var is_web: bool = OS.has_feature("web")
	var max_chasm_lights: int = 4 if is_web else 6
	var max_brazier_lights: int = 5 if is_web else 10

	for y: int in range(GameData.MAP_HEIGHT):
		for x: int in range(GameData.MAP_WIDTH):
			var pos: Vector2i = Vector2i(x, y)
			var kind: String = TacticalPathfinder.get_tile_kind(map_data, tile_overrides, pos)
			var elev: int = TacticalPathfinder.get_elevation(map_data, pos)
			var wp: Vector3 = GameData.grid_to_world(pos, elev)

			if kind == "chasm":
				if chasm_lights_spawned < max_chasm_lights and (x + y) % 4 == 0:
					chasm_lights_spawned += 1
					var cl: OmniLight3D = OmniLight3D.new()
					cl.light_color = pal["fluid_hot"] as Color
					cl.light_energy = 2.0
					cl.omni_range = 7.6
					cl.shadow_enabled = false
					cl.position = Vector3(wp.x, CHASM_FLUID_Y + 0.95, wp.z)
					terrain_root.add_child(cl)
				continue

			if kind == "bridge":
				_build_bridge_tile(terrain_root, pos, elev)
				continue

			# Seamless beveled floor column (TILE_SIZE * 1.002 removes vertical seam gaps)
			var top_y: float = float(elev) * ELEV_STEP
			var col_h: float = maxf(0.4, top_y - (-1.45))
			var key: String = "%.2f" % col_h
			if not box_cache.has(key):
				var bm: BoxMesh = BoxMesh.new()
				bm.size = Vector3(TILE_SIZE * 1.002, col_h, TILE_SIZE * 1.002)
				box_cache[key] = bm
			var slab: MeshInstance3D = MeshInstance3D.new()
			slab.mesh = box_cache[key] as BoxMesh
			slab.material_override = _floor_mat
			slab.position = Vector3(wp.x, top_y - col_h * 0.5, wp.z)
			slab.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			terrain_root.add_child(slab)

			# Dark stone cornice trim beneath cliff edges
			if elev > 0:
				var rim: MeshInstance3D = MeshInstance3D.new()
				var rm: BoxMesh = BoxMesh.new()
				rm.size = Vector3(TILE_SIZE * 1.012, 0.08, TILE_SIZE * 1.012)
				rim.mesh = rm
				rim.material_override = _plinth_mat
				rim.position = Vector3(wp.x, top_y - 0.095, wp.z)
				rim.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				terrain_root.add_child(rim)

			# Automatic 3D Stone Steps connecting adjacent walkable tiles with |elevA - elevB| == 1
			if TacticalPathfinder.is_walkable(map_data, tile_overrides, pos):
				_build_auto_stairs(terrain_root, map_data, tile_overrides, pos, elev, _floor_mat)

			# Subtle deterministic corner micro-debris scatter & biome floor accents
			_add_biome_floor_details(props_root, pos, wp, elev, kind, map_data, tile_overrides, rng)
			if kind == "floor" and rng.randf() < 0.34:
				_add_floor_micro_scatter(props_root, wp, rng)

			if kind == "hazard":
				var hz: MeshInstance3D = MeshInstance3D.new()
				var hm: PlaneMesh = PlaneMesh.new()
				hm.size = Vector2(TILE_SIZE * 0.80, TILE_SIZE * 0.80)
				hz.mesh = hm
				hz.material_override = hazard_mat
				hz.position = Vector3(wp.x, top_y + 0.032, wp.z)
				hz.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				terrain_root.add_child(hz)

			# Props & Landmarks
			match kind:
				"wall":
					var add_brazier: bool = (brazier_count < max_brazier_lights and ((x == 0 or x == 17 or y == 0 or y == 13) and (x + y) % 5 == 2))
					if add_brazier:
						brazier_count += 1
					_build_wall_prop(props_root, wp, add_brazier, pal["brazier_col"] as Color, rng)
				"pillar":
					var pn: Node3D = _build_pillar_prop(wp, pos, rng)
					props_root.add_child(pn)
					_pillar_nodes[pos] = pn
				"cover":
					_build_cover_prop(props_root, wp, rng)
				"enemy_base":
					var bn: Node3D = _build_enemy_base_prop(wp, pal["accent"] as Color)
					props_root.add_child(bn)
					_base_nodes[pos] = bn
				"objective":
					var onode: Node3D = _build_objective_prop(wp, pal["accent"] as Color)
					props_root.add_child(onode)
					_objective_nodes[pos] = onode
				"extraction":
					_build_extraction_pad(props_root, wp)
				"drop_zone":
					_build_drop_zone_pad(props_root, wp)

	# Freestanding Gothic pedestal braziers near flanks for warm-vs-cool contrast
	var flank_spots: Array[Vector2i] = [Vector2i(1, 1), Vector2i(16, 1), Vector2i(1, 12), Vector2i(16, 12)]
	for fpos: Vector2i in flank_spots:
		if brazier_count >= max_brazier_lights:
			break
		var fkind: String = TacticalPathfinder.get_tile_kind(map_data, tile_overrides, fpos)
		if fkind == "chasm" or fkind == "floor":
			var felev: int = TacticalPathfinder.get_elevation(map_data, fpos)
			var fwp: Vector3 = GameData.grid_to_world(fpos, felev)
			if fkind == "chasm":
				fwp.y = 0.0
			_build_freestanding_brazier(props_root, fwp, pal["brazier_col"] as Color)
			brazier_count += 1


func _setup_environment_and_lights(pal: Dictionary) -> void:
	var we: WorldEnvironment = WorldEnvironment.new()
	var env: Environment = Environment.new()
	var sky: Sky = Sky.new()
	var sky_mat: ProceduralSkyMaterial = ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = pal["sky_top"] as Color
	sky_mat.sky_horizon_color = pal["sky_horizon"] as Color
	sky_mat.ground_horizon_color = pal["sky_horizon"] as Color
	sky_mat.ground_bottom_color = pal["sky_bottom"] as Color
	sky.sky_material = sky_mat
	env.background_mode = Environment.BG_SKY
	env.sky = sky

	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = pal.get("ambient_fill", Color(0.22, 0.22, 0.24)) as Color
	env.ambient_light_energy = float(pal.get("ambient_energy", 0.74))
	env.ambient_light_sky_contribution = 0.24
	var is_web_env: bool = OS.has_feature("web")
	var is_forward_plus: bool = (not is_web_env) and (RenderingServer.get_current_rendering_method() != "gl_compatibility")
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.12 if is_web_env else 1.06
	env.tonemap_white = 6.5

	env.glow_enabled = true
	env.glow_intensity = 0.36 if is_web_env else 0.56
	env.glow_strength = 0.90
	env.glow_bloom = 0.16
	env.glow_hdr_threshold = 1.15

	env.ssao_enabled = is_forward_plus
	env.ssao_radius = 1.35
	env.ssao_intensity = 2.15
	env.ssao_power = 1.6

	env.ssil_enabled = is_forward_plus
	env.ssil_radius = 3.5
	env.ssil_intensity = 0.72

	env.adjustment_enabled = true
	env.adjustment_contrast = 1.06
	env.adjustment_saturation = 1.08

	var fog_col: Color = pal["fog"] as Color
	env.volumetric_fog_enabled = is_forward_plus
	if is_forward_plus:
		env.volumetric_fog_density = 0.014
		env.volumetric_fog_albedo = fog_col.lightened(0.32)
		env.volumetric_fog_emission = fog_col * 0.32
		env.volumetric_fog_emission_energy = 0.32
		env.volumetric_fog_length = 72.0
		env.fog_enabled = false
	else:
		env.fog_enabled = true
		env.fog_light_color = fog_col
		env.fog_density = 0.0075
		env.fog_sky_affect = 0.36

	we.environment = env
	add_child(we)

	var key_light: DirectionalLight3D = DirectionalLight3D.new()
	key_light.name = "KeyLight"
	key_light.light_color = pal["key_color"] as Color
	key_light.light_energy = float(pal.get("key_energy", 1.60))
	key_light.rotation_degrees = Vector3(-48.0, 38.0, 0.0)
	key_light.shadow_enabled = true
	key_light.shadow_blur = 1.25
	key_light.directional_shadow_max_distance = 75.0
	add_child(key_light)

	var fill_light: DirectionalLight3D = DirectionalLight3D.new()
	fill_light.name = "FillLight"
	fill_light.light_color = pal["fill_color"] as Color
	fill_light.light_energy = 0.58
	fill_light.rotation_degrees = Vector3(-28.0, -26.0, 0.0)
	fill_light.shadow_enabled = false
	add_child(fill_light)

	var rim_light: DirectionalLight3D = DirectionalLight3D.new()
	rim_light.name = "RimLight"
	rim_light.light_color = pal["accent"] as Color
	rim_light.light_energy = 0.34
	rim_light.rotation_degrees = Vector3(-22.0, 165.0, 0.0)
	rim_light.shadow_enabled = false
	add_child(rim_light)


func _build_plinth() -> void:
	var plinth_root: Node3D = Node3D.new()
	plinth_root.name = "DioramaPlinth"
	add_child(plinth_root)

	if _current_biome == "warp_sanctum":
		# Open floating obsidian-and-gold perimeter ring so the Warp Abyss glows straight through gaps!
		for cfg: Dictionary in [
			{"size": Vector3(38.0, 0.24, 0.36), "pos": Vector3(0.0, -2.65, 14.8)},
			{"size": Vector3(38.0, 0.24, 0.36), "pos": Vector3(0.0, -2.65, -14.8)},
			{"size": Vector3(0.36, 0.24, 29.9), "pos": Vector3(18.8, -2.65, 0.0)},
			{"size": Vector3(0.36, 0.24, 29.9), "pos": Vector3(-18.8, -2.65, 0.0)},
		]:
			var m_w: MeshInstance3D = MeshInstance3D.new()
			var bm_w: BoxMesh = BoxMesh.new()
			bm_w.size = cfg["size"] as Vector3
			m_w.mesh = bm_w
			m_w.material_override = _gold_mat
			m_w.position = cfg["pos"] as Vector3
			m_w.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			plinth_root.add_child(m_w)
		return

	var body_mat: Material = _plinth_mat
	var trim_mat: Material = _gold_mat
	if _current_biome == "gothic_basilica":
		body_mat = _marble_mat
	elif _current_biome == "hive_catacombs":
		body_mat = _bridge_deck_mat
		trim_mat = _hazard_mat

	var main_box: MeshInstance3D = MeshInstance3D.new()
	var mb: BoxMesh = BoxMesh.new()
	mb.size = Vector3(36.8, 2.8, 28.8)
	main_box.mesh = mb
	main_box.material_override = body_mat
	main_box.position = Vector3(0.0, -2.55, 0.0)
	plinth_root.add_child(main_box)

	var step_box: MeshInstance3D = MeshInstance3D.new()
	var sb: BoxMesh = BoxMesh.new()
	sb.size = Vector3(38.2, 0.9, 30.2)
	step_box.mesh = sb
	var dark_stone: StandardMaterial3D = StandardMaterial3D.new()
	dark_stone.albedo_color = Color(0.24, 0.22, 0.20) if _current_biome == "gothic_basilica" else Color(0.08, 0.09, 0.11)
	dark_stone.roughness = 0.84
	step_box.material_override = dark_stone
	step_box.position = Vector3(0.0, -3.55, 0.0)
	plinth_root.add_child(step_box)

	var edge_configs: Array[Dictionary] = [
		{"size": Vector3(37.2, 0.20, 0.24), "pos": Vector3(0.0, -1.16, 14.42)},
		{"size": Vector3(37.2, 0.20, 0.24), "pos": Vector3(0.0, -1.16, -14.42)},
		{"size": Vector3(0.24, 0.20, 29.0), "pos": Vector3(18.42, -1.16, 0.0)},
		{"size": Vector3(0.24, 0.20, 29.0), "pos": Vector3(-18.42, -1.16, 0.0)},
	]
	for cfg: Dictionary in edge_configs:
		var m: MeshInstance3D = MeshInstance3D.new()
		var bm: BoxMesh = BoxMesh.new()
		bm.size = cfg["size"] as Vector3
		m.mesh = bm
		m.material_override = trim_mat
		m.position = cfg["pos"] as Vector3
		plinth_root.add_child(m)

	if _current_biome == "hive_catacombs":
		for sx: float in [-18.3, 18.3]:
			for sz: float in [-14.3, 14.3]:
				var st: MeshInstance3D = MeshInstance3D.new()
				var stm: BoxMesh = BoxMesh.new()
				stm.size = Vector3(0.95, 2.9, 0.95)
				st.mesh = stm
				st.material_override = _iron_mat
				st.position = Vector3(sx, -2.4, sz)
				plinth_root.add_child(st)


func _build_distant_ruins_backdrop(pal: Dictionary) -> void:
	var bg_root: Node3D = Node3D.new()
	bg_root.name = "DistantGothicRuins"
	add_child(bg_root)

	var fc: Color = pal["fog"] as Color

	# Continuous atmospheric outer terrain skirt melting into volumetric mist
	var skirt: MeshInstance3D = MeshInstance3D.new()
	var skm: PlaneMesh = PlaneMesh.new()
	skm.size = Vector2(120.0, 120.0)
	skirt.mesh = skm
	var skmat: StandardMaterial3D = StandardMaterial3D.new()
	skmat.albedo_color = Color(fc.r * 1.15, fc.g * 1.10, fc.b * 1.08, 1.0)
	skmat.roughness = 0.96
	skmat.metallic = 0.04
	skirt.material_override = skmat
	skirt.position = Vector3(0.0, -1.55, 0.0)
	skirt.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bg_root.add_child(skirt)

	# Horizon mist deck beneath the diorama plinth (no floating boxy buttresses outside the walls)
	var mist_plane: MeshInstance3D = MeshInstance3D.new()
	var mp: PlaneMesh = PlaneMesh.new()
	mp.size = Vector2(220.0, 220.0)
	mist_plane.mesh = mp
	var mmat: StandardMaterial3D = StandardMaterial3D.new()
	mmat.albedo_color = Color(fc.r * 0.92, fc.g * 0.92, fc.b * 0.94, 1.0)
	mmat.roughness = 1.0
	mmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mist_plane.material_override = mmat
	mist_plane.position = Vector3(0.0, -8.5, 0.0)
	mist_plane.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bg_root.add_child(mist_plane)

	# Biome-themed horizon landmarks melting softly into fog
	var spire_mat: StandardMaterial3D = StandardMaterial3D.new()
	spire_mat.albedo_color = Color(fc.r * 0.92, fc.g * 0.90, fc.b * 0.94, 0.56)
	spire_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	spire_mat.roughness = 1.0
	spire_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 777 + int(_current_biome.hash())
	var segs: int = 4
	if _current_biome == "ashen_landing":
		# Volcanic basalt peaks & distant Ork smokestacks
		for i: int in range(16):
			var ang: float = (TAU / 16.0) * float(i) + rng.randf_range(-0.12, 0.12)
			var dist: float = rng.randf_range(34.0, 50.0)
			var peak: MeshInstance3D = MeshInstance3D.new()
			var pm_v: CylinderMesh = CylinderMesh.new()
			pm_v.top_radius = rng.randf_range(0.6, 2.2)
			pm_v.bottom_radius = rng.randf_range(4.8, 9.0)
			pm_v.height = rng.randf_range(12.0, 28.0)
			pm_v.radial_segments = 6
			peak.mesh = pm_v
			peak.material_override = spire_mat
			peak.position = Vector3(cos(ang) * dist, -10.0 + pm_v.height * 0.5, sin(ang) * dist)
			peak.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			bg_root.add_child(peak)
	elif _current_biome == "hive_catacombs":
		# Towering subterranean Hive mega-columns
		for i: int in range(14):
			var ang_h: float = (TAU / 14.0) * float(i)
			var dist_h: float = rng.randf_range(30.0, 44.0)
			var col_h: MeshInstance3D = MeshInstance3D.new()
			var chm: CylinderMesh = CylinderMesh.new()
			chm.top_radius = rng.randf_range(1.6, 2.8)
			chm.bottom_radius = chm.top_radius * 1.18
			chm.height = 46.0
			chm.radial_segments = 8
			col_h.mesh = chm
			col_h.material_override = spire_mat
			col_h.position = Vector3(cos(ang_h) * dist_h, 12.0, sin(ang_h) * dist_h)
			col_h.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			bg_root.add_child(col_h)
	elif _current_biome == "warp_sanctum":
		# Tilted floating obsidian monoliths & bobbing asteroid shards in the Warp storm!
		for i: int in range(16):
			var ang_w: float = (TAU / 16.0) * float(i) + rng.randf_range(-0.10, 0.10)
			var dist_w: float = rng.randf_range(26.0, 46.0)
			var shard: MeshInstance3D = MeshInstance3D.new()
			var swm: CylinderMesh = CylinderMesh.new()
			swm.top_radius = rng.randf_range(0.4, 1.4)
			swm.bottom_radius = rng.randf_range(1.2, 2.8)
			swm.height = rng.randf_range(8.0, 22.0)
			swm.radial_segments = 5
			shard.mesh = swm
			shard.material_override = _obsidian_mat
			var base_y: float = rng.randf_range(-3.0, 9.0)
			shard.position = Vector3(cos(ang_w) * dist_w, base_y, sin(ang_w) * dist_w)
			shard.rotation_degrees = Vector3(rng.randf_range(-18, 18), rng.randf_range(0, 180), rng.randf_range(-18, 18))
			shard.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			bg_root.add_child(shard)
			if i % 2 == 0:
				_bob_nodes.append({"node": shard, "base_y": base_y, "phase": rng.randf_range(0.0, TAU)})
	else:
		# Gothic Basilica towering bell spires
		for i: int in range(18):
			var ang: float = (TAU / 18.0) * float(i) + rng.randf_range(-0.10, 0.10)
			var dist: float = rng.randf_range(38.0, 54.0)
			var h: float = rng.randf_range(14.0, 28.0)
			var w: float = rng.randf_range(2.6, 5.2)
			var tower: MeshInstance3D = MeshInstance3D.new()
			var bm: CylinderMesh = CylinderMesh.new()
			bm.top_radius = w * 0.36
			bm.bottom_radius = w * 0.62
			bm.height = h
			bm.radial_segments = segs
			tower.mesh = bm
			tower.material_override = spire_mat
			tower.position = Vector3(cos(ang) * dist, -10.5 + h * 0.5, sin(ang) * dist)
			tower.rotation.y = ang + 0.785
			tower.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			bg_root.add_child(tower)
			var tip: MeshInstance3D = MeshInstance3D.new()
			var cm: CylinderMesh = CylinderMesh.new()
			cm.top_radius = 0.06
			cm.bottom_radius = w * 0.36
			cm.height = rng.randf_range(7.0, 14.0)
			cm.radial_segments = segs
			tip.mesh = cm
			tip.material_override = spire_mat
			tip.position = Vector3(tower.position.x, tower.position.y + h * 0.5 + cm.height * 0.5, tower.position.z)
			tip.rotation.y = ang + 0.785
			tip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			bg_root.add_child(tip)


func _build_ambient_particles(col: Color) -> void:
	var gp: GPUParticles3D = GPUParticles3D.new()
	gp.name = "AmbientEmbers"
	gp.amount = 110
	gp.lifetime = 6.5
	gp.preprocess = 3.0
	gp.position = Vector3(0, 2.2, 0)

	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(18.0, 2.5, 14.0)
	pm.direction = Vector3(0.18, 0.85, -0.10)
	pm.spread = 28.0
	pm.initial_velocity_min = 0.35
	pm.initial_velocity_max = 1.15
	pm.gravity = Vector3(0, 0.12, 0)
	pm.scale_min = 0.09
	pm.scale_max = 0.21
	pm.color = col
	gp.process_material = pm

	var qm: QuadMesh = QuadMesh.new()
	qm.size = Vector2(1.0, 1.0)
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_texture = _soft_puff_tex
	mat.albedo_color = col
	mat.emission_enabled = true
	mat.emission = col
	mat.emission_energy_multiplier = 2.6
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mat.billboard_keep_scale = true
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	gp.draw_pass_1 = qm
	gp.material_override = mat
	gp.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(gp)


func _make_fluid_mat(deep: Color, hot: Color, emission_str: float) -> Material:
	if _hazard_shader != null:
		var sm: ShaderMaterial = ShaderMaterial.new()
		sm.shader = _hazard_shader
		sm.set_shader_parameter("color_deep", deep)
		sm.set_shader_parameter("color_hot", hot)
		sm.set_shader_parameter("flow_speed", 0.25)
		sm.set_shader_parameter("emission_strength", emission_str)
		sm.set_shader_parameter("scale", 3.5)
		return sm
	var fb: StandardMaterial3D = StandardMaterial3D.new()
	fb.albedo_color = hot
	fb.emission_enabled = true
	fb.emission = hot
	fb.emission_energy_multiplier = 1.35
	return fb


func _build_bridge_tile(parent: Node3D, pos: Vector2i, elev: int) -> void:
	var wp: Vector3 = GameData.grid_to_world(pos, elev)
	var root: Node3D = Node3D.new()
	root.position = wp

	if _current_biome == "warp_sanctum":
		# Floating runic obsidian slab + magenta rune side-trim + hovering pylon crystal (no steel piers!)
		var slab_w: MeshInstance3D = MeshInstance3D.new()
		var swm: BoxMesh = BoxMesh.new()
		swm.size = Vector3(TILE_SIZE * 0.96, 0.24, TILE_SIZE * 0.96)
		slab_w.mesh = swm
		slab_w.material_override = _obsidian_mat
		slab_w.position = Vector3(0.0, -0.12, 0.0)
		root.add_child(slab_w)
		for sz: float in [-0.96, 0.96]:
			var rune_strip: MeshInstance3D = MeshInstance3D.new()
			var rsm: BoxMesh = BoxMesh.new()
			rsm.size = Vector3(TILE_SIZE * 0.94, 0.08, 0.09)
			rune_strip.mesh = rsm
			rune_strip.material_override = _warp_glow_mat
			rune_strip.position = Vector3(0.0, -0.02, sz)
			rune_strip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(rune_strip)
		var pylon: MeshInstance3D = MeshInstance3D.new()
		var pym_w: CylinderMesh = CylinderMesh.new()
		pym_w.top_radius = 0.24
		pym_w.bottom_radius = 0.04
		pym_w.height = 0.65
		pym_w.radial_segments = 4
		pylon.mesh = pym_w
		pylon.material_override = _gold_mat
		pylon.position = Vector3(0.0, -0.56, 0.0)
		pylon.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(pylon)
		parent.add_child(root)
		return

	var deck_mat: Material = _bridge_deck_mat
	var rail_mat: Material = _iron_mat
	var trim_mat: Material = _iron_mat
	if _current_biome == "gothic_basilica":
		deck_mat = _marble_mat
		rail_mat = _marble_mat
		trim_mat = _gold_mat
	elif _current_biome == "hive_catacombs":
		trim_mat = _hazard_mat

	var deck: MeshInstance3D = MeshInstance3D.new()
	var dm: BoxMesh = BoxMesh.new()
	dm.size = Vector3(TILE_SIZE * 0.99, 0.22, TILE_SIZE * 0.99)
	deck.mesh = dm
	deck.material_override = deck_mat
	deck.position = Vector3(0.0, -0.11, 0.0)
	deck.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	root.add_child(deck)

	for sz: float in [-0.92, 0.92]:
		var curb: MeshInstance3D = MeshInstance3D.new()
		var cm: BoxMesh = BoxMesh.new()
		cm.size = Vector3(TILE_SIZE * 0.98, 0.16, 0.12)
		curb.mesh = cm
		curb.material_override = trim_mat
		curb.position = Vector3(0.0, 0.08, sz)
		root.add_child(curb)

		var top_rail: MeshInstance3D = MeshInstance3D.new()
		var trm: BoxMesh = BoxMesh.new()
		trm.size = Vector3(TILE_SIZE * 0.98, 0.07, 0.08)
		top_rail.mesh = trm
		top_rail.material_override = rail_mat
		top_rail.position = Vector3(0.0, 0.36, sz)
		top_rail.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(top_rail)

		for px: float in [-0.82, 0.0, 0.82]:
			var post: MeshInstance3D = MeshInstance3D.new()
			var pm: BoxMesh = BoxMesh.new()
			pm.size = Vector3(0.10, 0.36, 0.10)
			post.mesh = pm
			post.material_override = rail_mat
			post.position = Vector3(px, 0.18, sz)
			post.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(post)

		var girder: MeshInstance3D = MeshInstance3D.new()
		var gm: BoxMesh = BoxMesh.new()
		gm.size = Vector3(TILE_SIZE * 0.98, 0.24, 0.14)
		girder.mesh = gm
		girder.material_override = rail_mat
		girder.position = Vector3(0.0, -0.32, sz * 0.85)
		root.add_child(girder)

		var pier_h: float = maxf(0.5, wp.y - (CHASM_FLUID_Y - 0.5))
		for lx: float in [-0.72, 0.72]:
			var pier: MeshInstance3D = MeshInstance3D.new()
			var pym: BoxMesh = BoxMesh.new()
			pym.size = Vector3(0.20, pier_h, 0.20)
			pier.mesh = pym
			pier.material_override = _marble_mat if _current_biome == "gothic_basilica" else _plinth_mat
			pier.position = Vector3(lx, -0.22 - pier_h * 0.5, sz * 0.78)
			root.add_child(pier)

	parent.add_child(root)


func _build_auto_stairs(parent: Node3D, map_data: Dictionary, tile_overrides: Dictionary, pos: Vector2i, elev: int, mat: Material) -> void:
	var wp: Vector3 = GameData.grid_to_world(pos, elev)
	var dirs: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]
	for d: Vector2i in dirs:
		var nb: Vector2i = pos + d
		if not TacticalPathfinder.is_inside(nb):
			continue
		if not TacticalPathfinder.is_walkable(map_data, tile_overrides, nb):
			continue
		var nb_elev: int = TacticalPathfinder.get_elevation(map_data, nb)
		if nb_elev == elev - 1:
			var dir3: Vector3 = Vector3(float(d.x), 0.0, float(d.y))
			var step_root: Node3D = Node3D.new()
			step_root.position = wp + dir3 * 0.84
			step_root.rotation.y = atan2(dir3.x, dir3.z)
			for s: int in range(4):
				var frac: float = float(s + 1) / 4.0
				var sm: MeshInstance3D = MeshInstance3D.new()
				var bm: BoxMesh = BoxMesh.new()
				bm.size = Vector3(1.24, ELEV_STEP * (1.0 - frac * 0.78), 0.28)
				sm.mesh = bm
				sm.material_override = mat
				sm.position = Vector3(0.0, -ELEV_STEP * frac * 0.48, 0.14 + float(s) * 0.12)
				step_root.add_child(sm)
			# Architectural dark-bronze/iron stepped side balustrades
			for sx: float in [-0.66, 0.66]:
				var rail_hi: MeshInstance3D = MeshInstance3D.new()
				var rhm: BoxMesh = BoxMesh.new()
				rhm.size = Vector3(0.11, 0.34, 0.56)
				rail_hi.mesh = rhm
				rail_hi.material_override = _iron_mat
				rail_hi.position = Vector3(sx, -ELEV_STEP * 0.06, 0.24)
				step_root.add_child(rail_hi)
				var cap_hi: MeshInstance3D = MeshInstance3D.new()
				var chm: BoxMesh = BoxMesh.new()
				chm.size = Vector3(0.14, 0.06, 0.58)
				cap_hi.mesh = chm
				cap_hi.material_override = _gold_mat
				cap_hi.position = Vector3(sx, -ELEV_STEP * 0.06 + 0.18, 0.24)
				step_root.add_child(cap_hi)
				var rail_lo: MeshInstance3D = MeshInstance3D.new()
				var rlm: BoxMesh = BoxMesh.new()
				rlm.size = Vector3(0.11, 0.28, 0.36)
				rail_lo.mesh = rlm
				rail_lo.material_override = _iron_mat
				rail_lo.position = Vector3(sx, -ELEV_STEP * 0.42, 0.56)
				step_root.add_child(rail_lo)
			parent.add_child(step_root)


func _build_freestanding_brazier(parent: Node3D, wp: Vector3, fire_col: Color) -> void:
	var node: Node3D = Node3D.new()
	node.position = wp
	var ped: MeshInstance3D = MeshInstance3D.new()
	var pm: CylinderMesh = CylinderMesh.new()
	pm.top_radius = 0.26
	pm.bottom_radius = 0.36
	pm.height = 1.05
	pm.radial_segments = 8
	ped.mesh = pm
	ped.material_override = _wall_mat
	ped.position = Vector3(0.0, 0.525, 0.0)
	node.add_child(ped)

	var bowl: MeshInstance3D = MeshInstance3D.new()
	var cm: CylinderMesh = CylinderMesh.new()
	cm.top_radius = 0.40
	cm.bottom_radius = 0.18
	cm.height = 0.24
	cm.radial_segments = 8
	bowl.mesh = cm
	bowl.material_override = _gold_mat
	bowl.position = Vector3(0.0, 1.14, 0.0)
	node.add_child(bowl)

	var flame_gp: GPUParticles3D = GPUParticles3D.new()
	flame_gp.amount = 14
	flame_gp.lifetime = 0.72
	flame_gp.preprocess = 0.5
	flame_gp.position = Vector3(0.0, 1.28, 0.0)
	var fpm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	fpm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	fpm.emission_sphere_radius = 0.16
	fpm.direction = Vector3(0, 1, 0)
	fpm.spread = 18.0
	fpm.initial_velocity_min = 0.65
	fpm.initial_velocity_max = 1.45
	fpm.gravity = Vector3(0, 0.35, 0)
	fpm.scale_min = 0.36
	fpm.scale_max = 0.72
	var grad: Gradient = Gradient.new()
	grad.offsets = PackedFloat32Array([0.0, 0.45, 1.0])
	grad.colors = PackedColorArray([
		Color(1.0, 0.94, 0.68, 0.95),
		Color(fire_col.r, fire_col.g, fire_col.b, 0.80),
		Color(fire_col.r * 0.4, fire_col.g * 0.2, fire_col.b * 0.1, 0.0)
	])
	var gtex: GradientTexture1D = GradientTexture1D.new()
	gtex.gradient = grad
	fpm.color_ramp = gtex
	flame_gp.process_material = fpm
	var fqm: QuadMesh = QuadMesh.new()
	fqm.size = Vector2(1.0, 1.0)
	var fmat: StandardMaterial3D = StandardMaterial3D.new()
	fmat.albedo_texture = _soft_puff_tex
	fmat.vertex_color_use_as_albedo = true
	fmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	fmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	fmat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	fmat.billboard_keep_scale = true
	fmat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	fmat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	flame_gp.draw_pass_1 = fqm
	flame_gp.material_override = fmat
	flame_gp.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.add_child(flame_gp)

	var fl: OmniLight3D = OmniLight3D.new()
	fl.light_color = fire_col
	fl.light_energy = 2.4
	fl.omni_range = 8.4
	fl.shadow_enabled = false
	fl.position = Vector3(0.0, 1.65, 0.0)
	node.add_child(fl)
	_flicker_lights.append({"light": fl, "base": 2.4, "phase": randf_range(0.0, TAU)})
	parent.add_child(node)


func _add_floor_micro_scatter(parent: Node3D, wp: Vector3, rng: RandomNumberGenerator) -> void:
	var cx: float = (-1.0 if rng.randf() < 0.5 else 1.0) * rng.randf_range(0.58, 0.84)
	var cz: float = (-1.0 if rng.randf() < 0.5 else 1.0) * rng.randf_range(0.58, 0.84)
	if rng.randf() < 0.35 and _crater_tex != null:
		var dec: MeshInstance3D = MeshInstance3D.new()
		var pm: PlaneMesh = PlaneMesh.new()
		var sz: float = rng.randf_range(0.95, 1.55)
		pm.size = Vector2(sz, sz)
		dec.mesh = pm
		var dm: StandardMaterial3D = StandardMaterial3D.new()
		dm.albedo_texture = _crater_tex
		dm.albedo_color = Color(1.0, 1.0, 1.0, 0.28)
		dm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		dm.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
		dec.material_override = dm
		dec.position = wp + Vector3(cx * 0.35, 0.018, cz * 0.35)
		dec.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(dec)
	else:
		var chip: MeshInstance3D = MeshInstance3D.new()
		var bm: BoxMesh = BoxMesh.new()
		bm.size = Vector3(rng.randf_range(0.14, 0.28), rng.randf_range(0.06, 0.14), rng.randf_range(0.14, 0.28))
		chip.mesh = bm
		chip.material_override = _iron_mat if _current_biome == "hive_catacombs" else _rubble_mat
		chip.position = wp + Vector3(cx, bm.size.y * 0.45, cz)
		chip.rotation_degrees = Vector3(rng.randf_range(-10, 10), rng.randf_range(0, 180), rng.randf_range(-10, 10))
		chip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(chip)


func _add_biome_floor_details(parent: Node3D, pos: Vector2i, wp: Vector3, elev: int, kind: String, map_data: Dictionary, tile_overrides: Dictionary, rng: RandomNumberGenerator) -> void:
	if _current_biome == "gothic_basilica":
		# Royal crimson & gold nave carpet runner down central aisle
		if (pos.y == 6 or pos.y == 7) and pos.x >= 3 and pos.x <= 12 and (kind == "floor" or kind == "drop_zone" or kind == "enemy_spawn" or kind == "cover"):
			var carpet: MeshInstance3D = MeshInstance3D.new()
			var cpm: PlaneMesh = PlaneMesh.new()
			cpm.size = Vector2(TILE_SIZE * 1.005, TILE_SIZE * 0.78)
			carpet.mesh = cpm
			carpet.material_override = _crimson_mat
			var cz_off: float = 0.22 if pos.y == 6 else -0.22
			carpet.position = wp + Vector3(0.0, 0.020, cz_off)
			carpet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			parent.add_child(carpet)
			var border: MeshInstance3D = MeshInstance3D.new()
			var brm: BoxMesh = BoxMesh.new()
			brm.size = Vector3(TILE_SIZE * 1.005, 0.024, 0.09)
			border.mesh = brm
			border.material_override = _gold_mat
			border.position = wp + Vector3(0.0, 0.012, -0.56 if pos.y == 6 else 0.56)
			border.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			parent.add_child(border)
	elif _current_biome == "hive_catacombs":
		# Creeping Tyranid chitin biofilm stains inside northeast brood nest (flush organic decals)
		if pos.x >= 11 and pos.y <= 7 and kind == "floor" and rng.randf() < 0.72:
			var bio: MeshInstance3D = MeshInstance3D.new()
			var bpm: PlaneMesh = PlaneMesh.new()
			var bsz: float = rng.randf_range(1.45, 2.25)
			bpm.size = Vector2(bsz, bsz * rng.randf_range(0.76, 1.18))
			bio.mesh = bpm
			var bmat: StandardMaterial3D = StandardMaterial3D.new()
			bmat.albedo_texture = _soft_puff_tex
			bmat.albedo_color = Color(0.24, 0.11, 0.34, 0.72)
			bmat.roughness = 0.28
			bmat.metallic = 0.12
			bmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			bmat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
			bio.material_override = bmat
			bio.position = wp + Vector3(rng.randf_range(-0.22, 0.22), 0.016, rng.randf_range(-0.22, 0.22))
			bio.rotation_degrees = Vector3(0.0, rng.randf_range(0.0, 180.0), 0.0)
			bio.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			parent.add_child(bio)
		# Yellow industrial hazard caution strip along chasm drop-offs
		for d: Vector2i in TacticalPathfinder.DIRS_4:
			if TacticalPathfinder.get_tile_kind(map_data, tile_overrides, pos + d) == "chasm":
				var strip: MeshInstance3D = MeshInstance3D.new()
				var stm: BoxMesh = BoxMesh.new()
				stm.size = Vector3(0.14 if d.x != 0 else TILE_SIZE * 0.94, 0.026, TILE_SIZE * 0.94 if d.x != 0 else 0.14)
				strip.mesh = stm
				strip.material_override = _hazard_mat
				strip.position = wp + Vector3(float(d.x) * 0.91, 0.013, float(d.y) * 0.91)
				strip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				parent.add_child(strip)
	elif _current_biome == "warp_sanctum":
		if elev == 2 and (kind == "floor" or kind == "boss_spawn") and pos.x == 15 and pos.y == 6:
			var ring: MeshInstance3D = MeshInstance3D.new()
			var rm_w: TorusMesh = TorusMesh.new()
			rm_w.inner_radius = 1.65
			rm_w.outer_radius = 1.82
			ring.mesh = rm_w
			ring.material_override = _gold_mat
			ring.position = wp + Vector3(0.0, 0.03, 0.0)
			ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			parent.add_child(ring)
		elif elev >= 1 and rng.randf() < 0.24:
			var vein: MeshInstance3D = MeshInstance3D.new()
			var vm: BoxMesh = BoxMesh.new()
			vm.size = Vector3(rng.randf_range(0.6, 1.3), 0.024, 0.07)
			vein.mesh = vm
			vein.material_override = _warp_glow_mat
			vein.position = wp + Vector3(rng.randf_range(-0.3, 0.3), 0.012, rng.randf_range(-0.3, 0.3))
			vein.rotation_degrees = Vector3(0.0, rng.randf_range(0, 180), 0.0)
			vein.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			parent.add_child(vein)


func _build_wall_prop(parent: Node3D, wp: Vector3, add_brazier: bool, fire_col: Color, rng: RandomNumberGenerator) -> void:
	var node: Node3D = Node3D.new()
	node.position = wp
	var wall_h: float = 2.28 + rng.randf_range(-0.08, 0.14)

	if _current_biome == "warp_sanctum":
		# Floating jagged obsidian monolith shard split by glowing magenta warp crack!
		var shard: MeshInstance3D = MeshInstance3D.new()
		var sm: CylinderMesh = CylinderMesh.new()
		sm.top_radius = 0.28
		sm.bottom_radius = 0.72
		sm.height = 3.25
		sm.radial_segments = 5
		shard.mesh = sm
		shard.material_override = _obsidian_mat
		shard.position = Vector3(0.0, 1.75, 0.0)
		shard.rotation_degrees = Vector3(rng.randf_range(-8, 8), rng.randf_range(0, 180), rng.randf_range(-8, 8))
		node.add_child(shard)
		var halo: MeshInstance3D = MeshInstance3D.new()
		var hm: TorusMesh = TorusMesh.new()
		hm.inner_radius = 0.72
		hm.outer_radius = 0.80
		halo.mesh = hm
		halo.material_override = _warp_glow_mat
		halo.position = Vector3(0.0, 1.65, 0.0)
		halo.rotation_degrees = Vector3(22.0, rng.randf_range(0, 90), -18.0)
		node.add_child(halo)
		_bob_nodes.append({"node": shard, "base_y": 1.75, "phase": rng.randf_range(0.0, TAU)})
		parent.add_child(node)
		return

	# Heavy footing
	var foot: MeshInstance3D = MeshInstance3D.new()
	var fm_b: BoxMesh = BoxMesh.new()
	fm_b.size = Vector3(TILE_SIZE * 1.01, 0.36, TILE_SIZE * 1.01)
	foot.mesh = fm_b
	foot.material_override = _marble_mat if _current_biome == "gothic_basilica" else _plinth_mat
	foot.position = Vector3(0, 0.18, 0)
	node.add_child(foot)

	var body: MeshInstance3D = MeshInstance3D.new()
	var bm: BoxMesh = BoxMesh.new()
	bm.size = Vector3(TILE_SIZE * 0.99, wall_h, TILE_SIZE * 0.99)
	body.mesh = bm
	body.material_override = _bridge_deck_mat if _current_biome == "hive_catacombs" else (_marble_mat if _current_biome == "gothic_basilica" else _wall_mat)
	body.position = Vector3(0, wall_h * 0.5, 0)
	node.add_child(body)

	if _current_biome == "hive_catacombs":
		# Industrial steel bulkhead: hazard stripe band + vertical promethium conduit pipes!
		var hz_band: MeshInstance3D = MeshInstance3D.new()
		var hbm: BoxMesh = BoxMesh.new()
		hbm.size = Vector3(TILE_SIZE * 1.02, 0.24, TILE_SIZE * 1.02)
		hz_band.mesh = hbm
		hz_band.material_override = _hazard_mat
		hz_band.position = Vector3(0, 0.62, 0)
		node.add_child(hz_band)
		for px: float in [-0.62, 0.0, 0.62]:
			var pipe: MeshInstance3D = MeshInstance3D.new()
			var pm_p: CylinderMesh = CylinderMesh.new()
			pm_p.top_radius = 0.10
			pm_p.bottom_radius = 0.10
			pm_p.height = wall_h + 0.16
			pm_p.radial_segments = 8
			pipe.mesh = pm_p
			pipe.material_override = _iron_mat
			pipe.position = Vector3(px, wall_h * 0.5 + 0.08, 0.98)
			node.add_child(pipe)
	elif _current_biome == "gothic_basilica":
		# Cathedral masonry wall with glowing amber stained-glass lancet windows & gold cornice
		var band_g: MeshInstance3D = MeshInstance3D.new()
		var bgm: BoxMesh = BoxMesh.new()
		bgm.size = Vector3(TILE_SIZE * 1.03, 0.14, TILE_SIZE * 1.03)
		band_g.mesh = bgm
		band_g.material_override = _gold_mat
		band_g.position = Vector3(0, wall_h - 0.04, 0)
		node.add_child(band_g)
		for side_z: float in [-0.99, 0.99]:
			var glass: MeshInstance3D = MeshInstance3D.new()
			var glm: BoxMesh = BoxMesh.new()
			glm.size = Vector3(0.46, 1.28, 0.06)
			glass.mesh = glm
			glass.material_override = _glass_amber_mat
			glass.position = Vector3(0.0, 1.28, side_z)
			glass.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			node.add_child(glass)
		for cx: float in [-0.64, 0.64]:
			var merlon_g: MeshInstance3D = MeshInstance3D.new()
			var mgm: BoxMesh = BoxMesh.new()
			mgm.size = Vector3(0.48, 0.42, 0.56)
			merlon_g.mesh = mgm
			merlon_g.material_override = _marble_mat
			merlon_g.position = Vector3(cx, wall_h + 0.22, 0.0)
			node.add_child(merlon_g)
			var cap_g: MeshInstance3D = MeshInstance3D.new()
			var cgm: BoxMesh = BoxMesh.new()
			cgm.size = Vector3(0.56, 0.09, 0.64)
			cap_g.mesh = cgm
			cap_g.material_override = _gold_mat
			cap_g.position = Vector3(cx, wall_h + 0.46, 0.0)
			node.add_child(cap_g)
	else:
		# Ashen Landing: Gothic basalt battlements + bolted red Ork scrap plates + rampart spikes
		var band: MeshInstance3D = MeshInstance3D.new()
		var bd_m: BoxMesh = BoxMesh.new()
		bd_m.size = Vector3(TILE_SIZE * 1.02, 0.12, TILE_SIZE * 1.02)
		band.mesh = bd_m
		band.material_override = _iron_mat
		band.position = Vector3(0, wall_h - 0.04, 0)
		node.add_child(band)
		for px: float in [-0.72, 0.72]:
			for pz: float in [-0.99, 0.99]:
				var rib: MeshInstance3D = MeshInstance3D.new()
				var rm: BoxMesh = BoxMesh.new()
				rm.size = Vector3(0.20, wall_h - 0.18, 0.10)
				rib.mesh = rm
				rib.material_override = _ork_red_mat if rng.randf() < 0.45 else _plinth_mat
				rib.position = Vector3(px, (wall_h - 0.18) * 0.5 + 0.12, pz)
				rib.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				node.add_child(rib)
		for cx: float in [-0.64, 0.64]:
			for cz: float in [-0.64, 0.64]:
				var merlon: MeshInstance3D = MeshInstance3D.new()
				var mm: BoxMesh = BoxMesh.new()
				mm.size = Vector3(0.54, 0.46, 0.54)
				merlon.mesh = mm
				merlon.material_override = _wall_mat
				merlon.position = Vector3(cx, wall_h + 0.25, cz)
				node.add_child(merlon)
				if rng.randf() < 0.35:
					var sp: MeshInstance3D = MeshInstance3D.new()
					var spm: CylinderMesh = CylinderMesh.new()
					spm.top_radius = 0.02
					spm.bottom_radius = 0.08
					spm.height = 0.42
					spm.radial_segments = 5
					sp.mesh = spm
					sp.material_override = _iron_mat
					sp.position = Vector3(cx, wall_h + 0.68, cz)
					node.add_child(sp)

	if add_brazier:
		var stand: MeshInstance3D = MeshInstance3D.new()
		var stm: CylinderMesh = CylinderMesh.new()
		stm.top_radius = 0.20
		stm.bottom_radius = 0.30
		stm.height = 0.28
		stand.mesh = stm
		stand.material_override = _iron_mat
		stand.position = Vector3(0, wall_h + 0.14, 0)
		node.add_child(stand)

		var bowl: MeshInstance3D = MeshInstance3D.new()
		var cm: CylinderMesh = CylinderMesh.new()
		cm.top_radius = 0.38
		cm.bottom_radius = 0.18
		cm.height = 0.26
		bowl.mesh = cm
		bowl.material_override = _gold_mat
		bowl.position = Vector3(0, wall_h + 0.36, 0)
		node.add_child(bowl)

		# Animated soft particle flame (NO solid glowing SphereMesh ball!)
		var flame_gp: GPUParticles3D = GPUParticles3D.new()
		flame_gp.amount = 14
		flame_gp.lifetime = 0.72
		flame_gp.preprocess = 0.5
		flame_gp.position = Vector3(0, wall_h + 0.48, 0)
		var fpm: ParticleProcessMaterial = ParticleProcessMaterial.new()
		fpm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
		fpm.emission_sphere_radius = 0.16
		fpm.direction = Vector3(0, 1, 0)
		fpm.spread = 18.0
		fpm.initial_velocity_min = 0.65
		fpm.initial_velocity_max = 1.45
		fpm.gravity = Vector3(0, 0.35, 0)
		fpm.scale_min = 0.38
		fpm.scale_max = 0.78
		var grad: Gradient = Gradient.new()
		grad.offsets = PackedFloat32Array([0.0, 0.45, 1.0])
		grad.colors = PackedColorArray([
			Color(1.0, 0.94, 0.68, 0.95),
			Color(fire_col.r, fire_col.g, fire_col.b, 0.80),
			Color(fire_col.r * 0.4, fire_col.g * 0.2, fire_col.b * 0.1, 0.0)
		])
		var gtex: GradientTexture1D = GradientTexture1D.new()
		gtex.gradient = grad
		fpm.color_ramp = gtex
		flame_gp.process_material = fpm
		var fqm: QuadMesh = QuadMesh.new()
		fqm.size = Vector2(1.0, 1.0)
		var fmat: StandardMaterial3D = StandardMaterial3D.new()
		fmat.albedo_texture = _soft_puff_tex
		fmat.vertex_color_use_as_albedo = true
		fmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		fmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		fmat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
		fmat.billboard_keep_scale = true
		fmat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		fmat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
		flame_gp.draw_pass_1 = fqm
		flame_gp.material_override = fmat
		flame_gp.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(flame_gp)

		var fl: OmniLight3D = OmniLight3D.new()
		fl.light_color = fire_col
		fl.light_energy = 2.0
		fl.omni_range = 6.8
		fl.shadow_enabled = false
		fl.position = Vector3(0, wall_h + 0.85, 0)
		node.add_child(fl)
		_flicker_lights.append({"light": fl, "base": 2.0, "phase": randf_range(0.0, TAU)})

	parent.add_child(node)


func _build_pillar_prop(wp: Vector3, pos: Vector2i, rng: RandomNumberGenerator) -> Node3D:
	var node: Node3D = Node3D.new()
	node.position = wp

	if _current_biome == "hive_catacombs":
		if pos.x >= 11 and pos.y <= 7:
			# Tyranid chitin bio-spire with glowing emerald spore bulbs inside NE nest!
			var base_t: MeshInstance3D = MeshInstance3D.new()
			var btm_t: CylinderMesh = CylinderMesh.new()
			btm_t.top_radius = 0.44
			btm_t.bottom_radius = 0.66
			btm_t.height = 0.36
			btm_t.radial_segments = 7
			base_t.mesh = btm_t
			base_t.material_override = _chitin_mat
			base_t.position = Vector3(0, 0.18, 0)
			node.add_child(base_t)
			var spire_t: MeshInstance3D = MeshInstance3D.new()
			var sm_t: CylinderMesh = CylinderMesh.new()
			sm_t.top_radius = 0.12
			sm_t.bottom_radius = 0.38
			sm_t.height = 2.45
			sm_t.radial_segments = 7
			spire_t.mesh = sm_t
			spire_t.material_override = _chitin_mat
			spire_t.position = Vector3(0, 1.50, 0)
			node.add_child(spire_t)
			var bulb: MeshInstance3D = MeshInstance3D.new()
			var blm: SphereMesh = SphereMesh.new()
			blm.radius = 0.22
			blm.height = 0.44
			bulb.mesh = blm
			bulb.material_override = _bio_glow_mat
			bulb.position = Vector3(0.24, 1.45, 0.14)
			node.add_child(bulb)
			return node
		else:
			# Industrial clustered refinery pipe stanchion
			var foot_i: MeshInstance3D = MeshInstance3D.new()
			var fim: BoxMesh = BoxMesh.new()
			fim.size = Vector3(1.20, 0.24, 1.20)
			foot_i.mesh = fim
			foot_i.material_override = _hazard_mat
			foot_i.position = Vector3(0, 0.12, 0)
			node.add_child(foot_i)
			for ox: float in [-0.24, 0.24]:
				for oz: float in [-0.24, 0.24]:
					var p_c: MeshInstance3D = MeshInstance3D.new()
					var pcm: CylinderMesh = CylinderMesh.new()
					pcm.top_radius = 0.15
					pcm.bottom_radius = 0.15
					pcm.height = 2.60
					pcm.radial_segments = 8
					p_c.mesh = pcm
					p_c.material_override = _bridge_deck_mat
					p_c.position = Vector3(ox, 1.42, oz)
					node.add_child(p_c)
			var collar: MeshInstance3D = MeshInstance3D.new()
			var clm: BoxMesh = BoxMesh.new()
			clm.size = Vector3(1.06, 0.18, 1.06)
			collar.mesh = clm
			collar.material_override = _iron_mat
			collar.position = Vector3(0, 1.55, 0)
			node.add_child(collar)
			return node

	if _current_biome == "warp_sanctum":
		# Obsidian rune obelisk + magenta channel + hovering gold diamond capstone
		var ob: MeshInstance3D = MeshInstance3D.new()
		var obm: CylinderMesh = CylinderMesh.new()
		obm.top_radius = 0.22
		obm.bottom_radius = 0.56
		obm.height = 2.65
		obm.radial_segments = 4
		ob.mesh = obm
		ob.material_override = _obsidian_mat
		ob.position = Vector3(0, 1.325, 0)
		ob.rotation_degrees = Vector3(0, 45, 0)
		node.add_child(ob)
		var rune: MeshInstance3D = MeshInstance3D.new()
		var rnm: BoxMesh = BoxMesh.new()
		rnm.size = Vector3(0.08, 1.75, 0.62)
		rune.mesh = rnm
		rune.material_override = _warp_glow_mat
		rune.position = Vector3(0, 1.35, 0)
		node.add_child(rune)
		var cap_w: MeshInstance3D = MeshInstance3D.new()
		var cwm: CylinderMesh = CylinderMesh.new()
		cwm.top_radius = 0.02
		cwm.bottom_radius = 0.28
		cwm.height = 0.54
		cwm.radial_segments = 4
		cap_w.mesh = cwm
		cap_w.material_override = _gold_mat
		cap_w.position = Vector3(0, 3.05, 0)
		node.add_child(cap_w)
		_bob_nodes.append({"node": cap_w, "base_y": 3.05, "phase": rng.randf_range(0.0, TAU)})
		return node

	var broken: bool = rng.randf() < 0.24
	var shaft_h: float = 1.95 if broken else 2.65
	var p_mat: Material = _marble_mat if _current_biome == "gothic_basilica" else _wall_mat

	var base: MeshInstance3D = MeshInstance3D.new()
	var bm: BoxMesh = BoxMesh.new()
	bm.size = Vector3(1.28, 0.34, 1.28)
	base.mesh = bm
	base.material_override = p_mat
	base.position = Vector3(0, 0.17, 0)
	node.add_child(base)

	var base_trim: MeshInstance3D = MeshInstance3D.new()
	var btm: BoxMesh = BoxMesh.new()
	btm.size = Vector3(1.10, 0.10, 1.10)
	base_trim.mesh = btm
	base_trim.material_override = _gold_mat if _current_biome == "gothic_basilica" else _iron_mat
	base_trim.position = Vector3(0, 0.38, 0)
	node.add_child(base_trim)

	var shaft: MeshInstance3D = MeshInstance3D.new()
	var sm: CylinderMesh = CylinderMesh.new()
	sm.top_radius = 0.42
	sm.bottom_radius = 0.48
	sm.height = shaft_h
	sm.radial_segments = 10 if _current_biome == "gothic_basilica" else 8
	shaft.mesh = sm
	shaft.material_override = p_mat
	shaft.position = Vector3(0, 0.42 + shaft_h * 0.5, 0)
	node.add_child(shaft)

	var mid_band: MeshInstance3D = MeshInstance3D.new()
	var mbm: CylinderMesh = CylinderMesh.new()
	mbm.top_radius = 0.50
	mbm.bottom_radius = 0.50
	mbm.height = 0.10
	mbm.radial_segments = 10 if _current_biome == "gothic_basilica" else 8
	mid_band.mesh = mbm
	mid_band.material_override = _gold_mat if _current_biome == "gothic_basilica" else _iron_mat
	mid_band.position = Vector3(0, 0.42 + shaft_h * 0.48, 0)
	node.add_child(mid_band)

	if not broken:
		var cap_band: MeshInstance3D = MeshInstance3D.new()
		var cbm: BoxMesh = BoxMesh.new()
		cbm.size = Vector3(1.14, 0.08, 1.14)
		cap_band.mesh = cbm
		cap_band.material_override = _gold_mat
		cap_band.position = Vector3(0, 0.42 + shaft_h + 0.04, 0)
		node.add_child(cap_band)

		var cap_abacus: MeshInstance3D = MeshInstance3D.new()
		var cam: BoxMesh = BoxMesh.new()
		cam.size = Vector3(1.28, 0.18, 1.28)
		cap_abacus.mesh = cam
		cap_abacus.material_override = p_mat
		cap_abacus.position = Vector3(0, 0.42 + shaft_h + 0.16, 0)
		node.add_child(cap_abacus)
	else:
		var stump: MeshInstance3D = MeshInstance3D.new()
		var stm: BoxMesh = BoxMesh.new()
		stm.size = Vector3(0.58, 0.22, 0.46)
		stump.mesh = stm
		stump.material_override = _rubble_mat
		stump.position = Vector3(0.14, 0.42 + shaft_h + 0.06, -0.08)
		stump.rotation_degrees = Vector3(12.0, 22.0, -8.0)
		node.add_child(stump)
	return node


func _build_cover_prop(parent: Node3D, wp: Vector3, rng: RandomNumberGenerator) -> void:
	# Biome-matched grimdark barricades with deterministic variation
	var node: Node3D = Node3D.new()
	node.position = wp
	node.rotation_degrees.y = rng.randf_range(-10.0, 10.0)

	if _current_biome == "warp_sanctum":
		# Jagged brass-bound obsidian ward crystal shards with glowing magenta fissure
		for cfg: Dictionary in [
			{"x": -0.34, "h": 0.72, "rot": Vector3(6, 18, -10)},
			{"x": 0.05, "h": 0.88, "rot": Vector3(-5, -12, 4)},
			{"x": 0.40, "h": 0.64, "rot": Vector3(8, 25, 11)}
		]:
			var shard: MeshInstance3D = MeshInstance3D.new()
			var sm: CylinderMesh = CylinderMesh.new()
			sm.top_radius = 0.08
			sm.bottom_radius = 0.28
			sm.height = float(cfg["h"])
			sm.radial_segments = 5
			shard.mesh = sm
			shard.material_override = _obsidian_mat
			shard.position = Vector3(float(cfg["x"]), float(cfg["h"]) * 0.48, 0.0)
			shard.rotation_degrees = cfg["rot"] as Vector3
			shard.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			node.add_child(shard)
		var core_f: MeshInstance3D = MeshInstance3D.new()
		var cfm: BoxMesh = BoxMesh.new()
		cfm.size = Vector3(0.18, 0.56, 0.14)
		core_f.mesh = cfm
		core_f.material_override = _warp_glow_mat
		core_f.position = Vector3(0.05, 0.34, 0.02)
		node.add_child(core_f)
		var base_bar: MeshInstance3D = MeshInstance3D.new()
		var bbm: BoxMesh = BoxMesh.new()
		bbm.size = Vector3(1.52, 0.14, 0.56)
		base_bar.mesh = bbm
		base_bar.material_override = _gold_mat
		base_bar.position = Vector3(0.0, 0.07, 0.0)
		node.add_child(base_bar)
	elif _current_biome == "gothic_basilica":
		# Carved marble gothic choir pew / gilded stone balustrade (NO sandbags!)
		var pew_base: MeshInstance3D = MeshInstance3D.new()
		var pbm: BoxMesh = BoxMesh.new()
		pbm.size = Vector3(1.56, 0.16, 0.58)
		pew_base.mesh = pbm
		pew_base.material_override = _marble_mat
		pew_base.position = Vector3(0.0, 0.08, 0.0)
		node.add_child(pew_base)
		var pew_body: MeshInstance3D = MeshInstance3D.new()
		var pb2: BoxMesh = BoxMesh.new()
		pb2.size = Vector3(1.44, 0.46, 0.34)
		pew_body.mesh = pb2
		pew_body.material_override = _crimson_mat if rng.randf() < 0.38 else _marble_mat
		pew_body.position = Vector3(0.0, 0.36, 0.0)
		node.add_child(pew_body)
		var pew_cap: MeshInstance3D = MeshInstance3D.new()
		var pcm: BoxMesh = BoxMesh.new()
		pcm.size = Vector3(1.58, 0.10, 0.48)
		pew_cap.mesh = pcm
		pew_cap.material_override = _gold_mat
		pew_cap.position = Vector3(0.0, 0.62, 0.0)
		node.add_child(pew_cap)
		for ex_g: float in [-0.66, 0.66]:
			var post_g: MeshInstance3D = MeshInstance3D.new()
			var pgm: BoxMesh = BoxMesh.new()
			pgm.size = Vector3(0.18, 0.64, 0.50)
			post_g.mesh = pgm
			post_g.material_override = _marble_mat
			post_g.position = Vector3(ex_g, 0.32, 0.0)
			node.add_child(post_g)
	elif _current_biome == "hive_catacombs":
		# Industrial riveted steel bulkhead shield + promethium storage canister
		var foot: MeshInstance3D = MeshInstance3D.new()
		var fm: BoxMesh = BoxMesh.new()
		fm.size = Vector3(1.60, 0.12, 0.62)
		foot.mesh = fm
		foot.material_override = _iron_mat
		foot.position = Vector3(0.0, 0.06, 0.0)
		node.add_child(foot)

		var plate: MeshInstance3D = MeshInstance3D.new()
		var pm: BoxMesh = BoxMesh.new()
		pm.size = Vector3(1.52, 0.54, 0.34)
		plate.mesh = pm
		plate.material_override = _bridge_deck_mat
		plate.position = Vector3(0.0, 0.34, 0.0)
		plate.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(plate)

		var stripe: MeshInstance3D = MeshInstance3D.new()
		var st_m: BoxMesh = BoxMesh.new()
		st_m.size = Vector3(1.48, 0.10, 0.38)
		stripe.mesh = st_m
		stripe.material_override = _hazard_mat
		stripe.position = Vector3(0.0, 0.52, 0.0)
		node.add_child(stripe)

		for rx: float in [-0.62, 0.0, 0.62]:
			var brace: MeshInstance3D = MeshInstance3D.new()
			var brm: BoxMesh = BoxMesh.new()
			brm.size = Vector3(0.10, 0.58, 0.48)
			brace.mesh = brm
			brace.material_override = _iron_mat
			brace.position = Vector3(rx, 0.29, 0.0)
			brace.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			node.add_child(brace)

		var barrel: MeshInstance3D = MeshInstance3D.new()
		var bcm: CylinderMesh = CylinderMesh.new()
		bcm.top_radius = 0.18
		bcm.bottom_radius = 0.18
		bcm.height = 0.48
		bcm.radial_segments = 10
		barrel.mesh = bcm
		barrel.material_override = _hazard_mat
		barrel.position = Vector3(0.64, 0.24, 0.32)
		node.add_child(barrel)
	else:
		# Ashen Landing: weathered Aegis barricade + sandbags + bolted red Ork scrap plate
		var foot2: MeshInstance3D = MeshInstance3D.new()
		var fm2: BoxMesh = BoxMesh.new()
		fm2.size = Vector3(1.56, 0.14, 0.62)
		foot2.mesh = fm2
		foot2.material_override = _plinth_mat
		foot2.position = Vector3(0.0, 0.07, 0.0)
		node.add_child(foot2)

		var wall: MeshInstance3D = MeshInstance3D.new()
		var wm: BoxMesh = BoxMesh.new()
		wm.size = Vector3(1.44, 0.42, 0.36)
		wall.mesh = wm
		wall.material_override = _ork_red_mat if rng.randf() < 0.38 else _wall_mat
		wall.position = Vector3(0.0, 0.35, -0.04)
		wall.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(wall)

		var lip: MeshInstance3D = MeshInstance3D.new()
		var lm: BoxMesh = BoxMesh.new()
		lm.size = Vector3(1.54, 0.09, 0.46)
		lip.mesh = lm
		lip.material_override = _gold_mat
		lip.position = Vector3(0.0, 0.56, -0.04)
		lip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(lip)

		var slit: MeshInstance3D = MeshInstance3D.new()
		var slm: BoxMesh = BoxMesh.new()
		slm.size = Vector3(0.84, 0.06, 0.04)
		slit.mesh = slm
		var slmat: StandardMaterial3D = StandardMaterial3D.new()
		slmat.albedo_color = Color(1.0, 0.48, 0.14)
		slmat.emission_enabled = true
		slmat.emission = Color(1.0, 0.48, 0.14)
		slmat.emission_energy_multiplier = 1.6
		slit.material_override = slmat
		slit.position = Vector3(0.0, 0.38, 0.145)
		slit.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(slit)

		var crate: MeshInstance3D = MeshInstance3D.new()
		var crm: BoxMesh = BoxMesh.new()
		crm.size = Vector3(0.26, 0.24, 0.26)
		crate.mesh = crm
		crate.material_override = _iron_mat
		crate.position = Vector3(0.62, 0.12, 0.30)
		crate.rotation_degrees = Vector3(0.0, 14.0, 0.0)
		crate.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(crate)

		for bx: float in [-0.48, 0.0, 0.48]:
			var rib_b: MeshInstance3D = MeshInstance3D.new()
			var rbm: BoxMesh = BoxMesh.new()
			rbm.size = Vector3(0.14, 0.40, 0.22)
			rib_b.mesh = rbm
			rib_b.material_override = _iron_mat
			rib_b.rotation_degrees = Vector3(18.0, 0.0, 0.0)
			rib_b.position = Vector3(bx, 0.22, 0.16)
			rib_b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			node.add_child(rib_b)

		for ex: float in [-0.70, 0.70]:
			var buttress: MeshInstance3D = MeshInstance3D.new()
			var btm: BoxMesh = BoxMesh.new()
			btm.size = Vector3(0.14, 0.56, 0.48)
			buttress.mesh = btm
			buttress.material_override = _iron_mat
			buttress.position = Vector3(ex, 0.28, -0.02)
			buttress.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			node.add_child(buttress)

	parent.add_child(node)


func _add_crater_decal(parent: Node3D, size_m: float, y_offset: float = 0.025) -> void:
	if _crater_tex == null:
		return
	var decal: MeshInstance3D = MeshInstance3D.new()
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(size_m, size_m)
	decal.mesh = pm
	var dm: StandardMaterial3D = StandardMaterial3D.new()
	dm.albedo_texture = _crater_tex
	dm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	dm.roughness = 0.96
	dm.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	decal.material_override = dm
	decal.position = Vector3(0.0, y_offset, 0.0)
	decal.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(decal)


func _build_enemy_base_prop(wp: Vector3, _accent: Color) -> Node3D:
	# Sculpted full-3D Ork Bastion Fortress (ZERO 2D sprite billboard!)
	var node: Node3D = Node3D.new()
	node.position = wp
	_add_crater_decal(node, 2.40, 0.022)

	var rust_mat: StandardMaterial3D = StandardMaterial3D.new()
	rust_mat.albedo_color = Color(0.20, 0.15, 0.13)
	rust_mat.metallic = 0.38
	rust_mat.roughness = 0.82

	var red_plate_mat: StandardMaterial3D = StandardMaterial3D.new()
	red_plate_mat.albedo_color = Color(0.34, 0.10, 0.08)
	red_plate_mat.metallic = 0.26
	red_plate_mat.roughness = 0.78

	var furnace_mat: StandardMaterial3D = StandardMaterial3D.new()
	furnace_mat.albedo_color = Color(0.96, 0.38, 0.10)
	furnace_mat.emission_enabled = true
	furnace_mat.emission = Color(0.96, 0.32, 0.08)
	furnace_mat.emission_energy_multiplier = 1.65

	# Octagonal riveted plinth
	var plinth: MeshInstance3D = MeshInstance3D.new()
	var pm: CylinderMesh = CylinderMesh.new()
	pm.top_radius = 0.96
	pm.bottom_radius = 1.12
	pm.height = 0.24
	pm.radial_segments = 8
	plinth.mesh = pm
	plinth.material_override = _bridge_deck_mat
	plinth.position = Vector3(0.0, 0.12, 0.0)
	plinth.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	node.add_child(plinth)

	# Heavy lower bunker block
	var bunker: MeshInstance3D = MeshInstance3D.new()
	var bm: BoxMesh = BoxMesh.new()
	bm.size = Vector3(1.56, 1.06, 1.56)
	bunker.mesh = bm
	bunker.material_override = rust_mat
	bunker.position = Vector3(0.0, 0.76, 0.0)
	node.add_child(bunker)

	# Corner armored steel buttresses + iron spikes
	for sx: float in [-0.78, 0.78]:
		for sz: float in [-0.78, 0.78]:
			var post: MeshInstance3D = MeshInstance3D.new()
			var postm: BoxMesh = BoxMesh.new()
			postm.size = Vector3(0.24, 1.24, 0.24)
			post.mesh = postm
			post.material_override = red_plate_mat
			post.position = Vector3(sx, 0.84, sz)
			node.add_child(post)

			var spike: MeshInstance3D = MeshInstance3D.new()
			var spm: CylinderMesh = CylinderMesh.new()
			spm.top_radius = 0.015
			spm.bottom_radius = 0.07
			spm.height = 0.34
			spm.radial_segments = 6
			spike.mesh = spm
			spike.material_override = _iron_mat
			spike.position = Vector3(sx, 1.62, sz)
			node.add_child(spike)

	# Front glowing molten furnace grate
	var glow_core: MeshInstance3D = MeshInstance3D.new()
	var gcm: BoxMesh = BoxMesh.new()
	gcm.size = Vector3(0.66, 0.56, 0.14)
	glow_core.mesh = gcm
	glow_core.material_override = furnace_mat
	glow_core.position = Vector3(0.0, 0.68, 0.74)
	node.add_child(glow_core)

	for bx: float in [-0.24, -0.08, 0.08, 0.24]:
		var bar: MeshInstance3D = MeshInstance3D.new()
		var barm: CylinderMesh = CylinderMesh.new()
		barm.top_radius = 0.025
		barm.bottom_radius = 0.025
		barm.height = 0.62
		bar.mesh = barm
		bar.material_override = _iron_mat
		bar.position = Vector3(bx, 0.68, 0.82)
		node.add_child(bar)

	# Upper turret bastion + battlements
	var upper: MeshInstance3D = MeshInstance3D.new()
	var um: CylinderMesh = CylinderMesh.new()
	um.top_radius = 0.62
	um.bottom_radius = 0.72
	um.height = 0.72
	um.radial_segments = 8
	upper.mesh = um
	upper.material_override = red_plate_mat
	upper.position = Vector3(0.0, 1.62, 0.0)
	node.add_child(upper)

	# Slowly rotating Twin-Barrel Ork Autocannon Turret!
	var turret: Node3D = Node3D.new()
	turret.position = Vector3(0.0, 2.12, 0.0)
	var t_body: MeshInstance3D = MeshInstance3D.new()
	var tbm: BoxMesh = BoxMesh.new()
	tbm.size = Vector3(0.68, 0.42, 0.78)
	t_body.mesh = tbm
	t_body.material_override = _iron_mat
	turret.add_child(t_body)
	for ox: float in [-0.14, 0.14]:
		var barrel: MeshInstance3D = MeshInstance3D.new()
		var brm: CylinderMesh = CylinderMesh.new()
		brm.top_radius = 0.065
		brm.bottom_radius = 0.075
		brm.height = 0.96
		brm.radial_segments = 8
		barrel.mesh = brm
		barrel.material_override = _iron_mat
		barrel.position = Vector3(ox, 0.04, 0.68)
		barrel.rotation_degrees = Vector3(90.0, 0.0, 0.0)
		turret.add_child(barrel)
	node.add_child(turret)
	_spin_nodes.append(turret)

	# Crooked smoking iron chimney
	var stack: MeshInstance3D = MeshInstance3D.new()
	var sm_ch: CylinderMesh = CylinderMesh.new()
	sm_ch.top_radius = 0.12
	sm_ch.bottom_radius = 0.16
	sm_ch.height = 1.65
	sm_ch.radial_segments = 8
	stack.mesh = sm_ch
	stack.material_override = _iron_mat
	stack.position = Vector3(0.62, 1.98, -0.46)
	stack.rotation_degrees = Vector3(-8.0, 0.0, -10.0)
	node.add_child(stack)

	var soot: GPUParticles3D = GPUParticles3D.new()
	soot.amount = 14
	soot.lifetime = 2.0
	soot.preprocess = 1.0
	soot.position = Vector3(0.76, 2.86, -0.58)
	var spm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	spm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	spm.emission_sphere_radius = 0.12
	spm.direction = Vector3(0.15, 1.0, -0.05)
	spm.spread = 20.0
	spm.initial_velocity_min = 0.45
	spm.initial_velocity_max = 0.95
	spm.gravity = Vector3(0, 0.15, 0)
	spm.scale_min = 0.35
	spm.scale_max = 0.78
	var sgrad: Gradient = Gradient.new()
	sgrad.offsets = PackedFloat32Array([0.0, 0.35, 1.0])
	sgrad.colors = PackedColorArray([Color(0.20, 0.18, 0.16, 0.55), Color(0.14, 0.13, 0.12, 0.38), Color(0.10, 0.10, 0.10, 0.0)])
	var sgtex: GradientTexture1D = GradientTexture1D.new()
	sgtex.gradient = sgrad
	spm.color_ramp = sgtex
	soot.process_material = spm
	var sqm: QuadMesh = QuadMesh.new()
	sqm.size = Vector2(1.0, 1.0)
	var smat: StandardMaterial3D = StandardMaterial3D.new()
	smat.albedo_texture = _soft_puff_tex
	smat.vertex_color_use_as_albedo = true
	smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	smat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	smat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	smat.billboard_keep_scale = true
	smat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	soot.draw_pass_1 = sqm
	soot.material_override = smat
	soot.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.add_child(soot)

	var bl: OmniLight3D = OmniLight3D.new()
	bl.light_color = Color(1.0, 0.42, 0.12)
	bl.light_energy = 2.1
	bl.omni_range = 6.2
	bl.shadow_enabled = false
	bl.position = Vector3(0.0, 1.0, 1.05)
	node.add_child(bl)
	_flicker_lights.append({"light": bl, "base": 2.1, "phase": randf_range(0.0, TAU)})
	return node


func _build_objective_prop(wp: Vector3, accent: Color) -> Node3D:
	# Sculpted multi-part 3D grimdark monuments (NO ugly white PrismMesh!)
	var node: Node3D = Node3D.new()
	node.position = wp

	if _current_biome == "hive_catacombs":
		# Tyranid Synaptic Beacon: chitinous capillary spire + 4 buttress tendrils + glowing psychic sacs
		var base: MeshInstance3D = MeshInstance3D.new()
		var bm: CylinderMesh = CylinderMesh.new()
		bm.top_radius = 0.68
		bm.bottom_radius = 0.92
		bm.height = 0.34
		bm.radial_segments = 8
		base.mesh = bm
		base.material_override = _chitin_mat
		base.position = Vector3(0, 0.17, 0)
		node.add_child(base)

		var spire: MeshInstance3D = MeshInstance3D.new()
		var sm: CylinderMesh = CylinderMesh.new()
		sm.top_radius = 0.14
		sm.bottom_radius = 0.44
		sm.height = 2.45
		sm.radial_segments = 8
		spire.mesh = sm
		spire.material_override = _chitin_mat
		spire.position = Vector3(0, 1.48, 0)
		node.add_child(spire)

		var sac_mat: StandardMaterial3D = StandardMaterial3D.new()
		sac_mat.albedo_color = Color(0.24, 0.98, 0.44)
		sac_mat.emission_enabled = true
		sac_mat.emission = Color(0.28, 1.0, 0.46)
		sac_mat.emission_energy_multiplier = 2.8
		sac_mat.roughness = 0.25

		for i: int in range(4):
			var ang: float = float(i) * (TAU / 4.0) + 0.4
			var rib: MeshInstance3D = MeshInstance3D.new()
			var rm: CapsuleMesh = CapsuleMesh.new()
			rm.radius = 0.10
			rm.height = 1.45
			rib.mesh = rm
			rib.material_override = _chitin_mat
			rib.position = Vector3(cos(ang) * 0.46, 0.85, sin(ang) * 0.46)
			rib.rotation = Vector3(sin(ang) * 0.38, 0.0, -cos(ang) * 0.38)
			node.add_child(rib)

		for s_i: int in range(3):
			var sa: float = float(s_i) * (TAU / 3.0)
			var sac: MeshInstance3D = MeshInstance3D.new()
			var scm: SphereMesh = SphereMesh.new()
			scm.radius = 0.24 if s_i < 2 else 0.30
			scm.height = scm.radius * 2.2
			sac.mesh = scm
			sac.material_override = sac_mat
			var sy: float = 1.25 + float(s_i) * 0.50
			sac.position = Vector3(cos(sa) * 0.28, sy, sin(sa) * 0.28)
			node.add_child(sac)

		_add_monument_particles(node, Color(0.32, 1.0, 0.48), 16, Vector3(0, 1.3, 0))
		var ol_c: OmniLight3D = OmniLight3D.new()
		ol_c.light_color = Color(0.28, 1.0, 0.44)
		ol_c.light_energy = 2.6
		ol_c.omni_range = 6.5
		ol_c.position = Vector3(0, 1.85, 0)
		node.add_child(ol_c)
		_flicker_lights.append({"light": ol_c, "base": 2.6, "phase": randf_range(0.0, TAU)})

	elif _current_biome == "warp_sanctum":
		# Chaos Warp Relay: levitating obsidian monolith + 2 counter-rotating brass rings + magenta fissure
		var dais: MeshInstance3D = MeshInstance3D.new()
		var dm: CylinderMesh = CylinderMesh.new()
		dm.top_radius = 0.72
		dm.bottom_radius = 0.90
		dm.height = 0.44
		dm.radial_segments = 8
		dais.mesh = dm
		dais.material_override = _obsidian_mat
		dais.position = Vector3(0, 0.22, 0)
		node.add_child(dais)

		var trim: MeshInstance3D = MeshInstance3D.new()
		var tm_b: TorusMesh = TorusMesh.new()
		tm_b.inner_radius = 0.68
		tm_b.outer_radius = 0.76
		trim.mesh = tm_b
		trim.material_override = _gold_mat
		trim.position = Vector3(0, 0.44, 0)
		node.add_child(trim)

		var bob: Node3D = Node3D.new()
		bob.position = Vector3(0, 1.75, 0)
		var mono: MeshInstance3D = MeshInstance3D.new()
		var mm: CylinderMesh = CylinderMesh.new()
		mm.top_radius = 0.08
		mm.bottom_radius = 0.36
		mm.height = 1.85
		mm.radial_segments = 4
		mono.mesh = mm
		mono.material_override = _obsidian_mat
		bob.add_child(mono)

		var core: MeshInstance3D = MeshInstance3D.new()
		var crm: CylinderMesh = CylinderMesh.new()
		crm.top_radius = 0.14
		crm.bottom_radius = 0.14
		crm.height = 1.15
		crm.radial_segments = 8
		core.mesh = crm
		var em_w: StandardMaterial3D = StandardMaterial3D.new()
		em_w.albedo_color = accent
		em_w.emission_enabled = true
		em_w.emission = accent
		em_w.emission_energy_multiplier = 3.2
		core.material_override = em_w
		bob.add_child(core)

		var ring1: MeshInstance3D = MeshInstance3D.new()
		var r1m: TorusMesh = TorusMesh.new()
		r1m.inner_radius = 0.64
		r1m.outer_radius = 0.70
		ring1.mesh = r1m
		ring1.material_override = _gold_mat
		ring1.rotation_degrees = Vector3(28.0, 0.0, 16.0)
		bob.add_child(ring1)
		_spin_nodes.append(ring1)

		var ring2: MeshInstance3D = MeshInstance3D.new()
		var r2m: TorusMesh = TorusMesh.new()
		r2m.inner_radius = 0.50
		r2m.outer_radius = 0.55
		ring2.mesh = r2m
		ring2.material_override = _gold_mat
		ring2.rotation_degrees = Vector3(-34.0, 45.0, -22.0)
		bob.add_child(ring2)
		_spin_nodes.append(ring2)

		node.add_child(bob)
		_bob_nodes.append({"node": bob, "base_y": 1.75, "phase": randf_range(0.0, TAU)})
		_add_monument_particles(node, accent, 18, Vector3(0, 1.5, 0))

		var ol_w: OmniLight3D = OmniLight3D.new()
		ol_w.light_color = accent
		ol_w.light_energy = 2.8
		ol_w.omni_range = 6.8
		ol_w.position = Vector3(0, 1.85, 0)
		node.add_child(ol_w)
		_flicker_lights.append({"light": ol_w, "base": 2.8, "phase": randf_range(0.0, TAU)})

	else:
		# Gothic Basilica (Fallen Cipher): marble reliquary canopy + floating encrypted holo-tome
		var altar: MeshInstance3D = MeshInstance3D.new()
		var am: BoxMesh = BoxMesh.new()
		am.size = Vector3(1.42, 0.48, 1.42)
		altar.mesh = am
		altar.material_override = _wall_mat
		altar.position = Vector3(0, 0.24, 0)
		node.add_child(altar)

		var top_slab: MeshInstance3D = MeshInstance3D.new()
		var tsm: BoxMesh = BoxMesh.new()
		tsm.size = Vector3(1.18, 0.14, 1.18)
		top_slab.mesh = tsm
		top_slab.material_override = _gold_mat
		top_slab.position = Vector3(0, 0.54, 0)
		node.add_child(top_slab)

		for sx: float in [-0.50, 0.50]:
			for sz: float in [-0.50, 0.50]:
				var col: MeshInstance3D = MeshInstance3D.new()
				var cm: CylinderMesh = CylinderMesh.new()
				cm.top_radius = 0.08
				cm.bottom_radius = 0.10
				cm.height = 1.65
				col.mesh = cm
				col.material_override = _wall_mat
				col.position = Vector3(sx, 1.38, sz)
				node.add_child(col)

		var canopy: MeshInstance3D = MeshInstance3D.new()
		var cpm: BoxMesh = BoxMesh.new()
		cpm.size = Vector3(1.26, 0.20, 1.26)
		canopy.mesh = cpm
		canopy.material_override = _gold_mat
		canopy.position = Vector3(0, 2.26, 0)
		node.add_child(canopy)

		var tome_bob: Node3D = Node3D.new()
		tome_bob.position = Vector3(0, 1.38, 0)
		var tome: MeshInstance3D = MeshInstance3D.new()
		var tbm: BoxMesh = BoxMesh.new()
		tbm.size = Vector3(0.46, 0.14, 0.34)
		tome.mesh = tbm
		var tmat: StandardMaterial3D = StandardMaterial3D.new()
		tmat.albedo_color = Color(0.32, 0.96, 0.62)
		tmat.emission_enabled = true
		tmat.emission = Color(0.42, 1.0, 0.68)
		tmat.emission_energy_multiplier = 2.6
		tome.material_override = tmat
		tome.rotation_degrees = Vector3(18.0, 25.0, 0.0)
		tome_bob.add_child(tome)
		node.add_child(tome_bob)
		_spin_nodes.append(tome_bob)
		_bob_nodes.append({"node": tome_bob, "base_y": 1.38, "phase": 0.0})
		_add_monument_particles(node, Color(0.98, 0.86, 0.42), 14, Vector3(0, 1.2, 0))

		var ol_b: OmniLight3D = OmniLight3D.new()
		ol_b.light_color = Color(0.45, 0.98, 0.68)
		ol_b.light_energy = 2.4
		ol_b.omni_range = 6.0
		ol_b.position = Vector3(0, 1.55, 0)
		node.add_child(ol_b)

	return node


func _add_monument_particles(parent: Node3D, col: Color, amount: int, offset: Vector3) -> void:
	var gp: GPUParticles3D = GPUParticles3D.new()
	gp.amount = amount
	gp.lifetime = 2.2
	gp.preprocess = 1.0
	gp.position = offset
	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	pm.emission_sphere_radius = 0.52
	pm.direction = Vector3(0, 1, 0)
	pm.spread = 28.0
	pm.initial_velocity_min = 0.35
	pm.initial_velocity_max = 0.95
	pm.gravity = Vector3(0, 0.25, 0)
	pm.scale_min = 0.10
	pm.scale_max = 0.24
	pm.color = col
	gp.process_material = pm
	var qm: QuadMesh = QuadMesh.new()
	qm.size = Vector2(1.0, 1.0)
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_texture = _soft_puff_tex
	mat.albedo_color = col
	mat.emission_enabled = true
	mat.emission = col
	mat.emission_energy_multiplier = 2.2
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mat.billboard_keep_scale = true
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	gp.draw_pass_1 = qm
	gp.material_override = mat
	gp.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(gp)


func _build_grounded_zone_marker(parent: Node3D, wp: Vector3, col: Color) -> void:
	# Sleek corner brackets + faint ground decal (NO giant glowing TorusMesh donuts!)
	var root: Node3D = Node3D.new()
	root.position = wp + Vector3(0.0, 0.028, 0.0)

	var decal: MeshInstance3D = MeshInstance3D.new()
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(TILE_SIZE * 0.80, TILE_SIZE * 0.80)
	decal.mesh = pm
	var dm: StandardMaterial3D = StandardMaterial3D.new()
	dm.albedo_texture = _soft_puff_tex
	dm.albedo_color = Color(col.r, col.g, col.b, 0.28)
	dm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	dm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dm.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	decal.material_override = dm
	decal.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(decal)

	var br_mat: StandardMaterial3D = StandardMaterial3D.new()
	br_mat.albedo_color = Color(col.r, col.g, col.b, 0.88)
	br_mat.emission_enabled = true
	br_mat.emission = col
	br_mat.emission_energy_multiplier = 0.85
	br_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	for sx: float in [-1.0, 1.0]:
		for sz: float in [-1.0, 1.0]:
			var bx: MeshInstance3D = MeshInstance3D.new()
			var bxm: BoxMesh = BoxMesh.new()
			bxm.size = Vector3(0.36, 0.03, 0.08)
			bx.mesh = bxm
			bx.material_override = br_mat
			bx.position = Vector3(sx * 0.62, 0.015, sz * 0.78)
			bx.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(bx)
			var bz: MeshInstance3D = MeshInstance3D.new()
			var bzm: BoxMesh = BoxMesh.new()
			bzm.size = Vector3(0.08, 0.03, 0.36)
			bz.mesh = bzm
			bz.material_override = br_mat
			bz.position = Vector3(sx * 0.78, 0.015, sz * 0.62)
			bz.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(bz)

	parent.add_child(root)


func _build_extraction_pad(parent: Node3D, wp: Vector3) -> void:
	_build_grounded_zone_marker(parent, wp, Color(0.22, 0.96, 0.58))


func _build_drop_zone_pad(parent: Node3D, wp: Vector3) -> void:
	_build_grounded_zone_marker(parent, wp, Color(0.26, 0.86, 1.0))


func destroy_pillar(pos: Vector2i) -> void:
	if _pillar_nodes.has(pos):
		var n: Node3D = _pillar_nodes[pos] as Node3D
		if n != null and is_instance_valid(n):
			var wp: Vector3 = n.position
			n.queue_free()
			_pillar_nodes.erase(pos)
			_build_rubble_pile(wp)


func destroy_base(pos: Vector2i) -> void:
	if _base_nodes.has(pos):
		var n: Node3D = _base_nodes[pos] as Node3D
		if n != null and is_instance_valid(n):
			var wp: Vector3 = n.position
			n.queue_free()
			_base_nodes.erase(pos)
			_build_smoking_crater(wp)


func destroy_objective(pos: Vector2i, is_pickup: bool = false) -> void:
	if not _objective_nodes.has(pos):
		return
	var n: Node3D = _objective_nodes[pos] as Node3D
	_objective_nodes.erase(pos)
	if n != null and is_instance_valid(n):
		var wp: Vector3 = n.position
		n.queue_free()
		if is_pickup:
			_build_grounded_zone_marker(self, wp, Color(0.98, 0.86, 0.32))
		else:
			_build_smoking_crater(wp)


func _build_smoking_crater(wp: Vector3) -> void:
	var pile: Node3D = Node3D.new()
	pile.position = wp
	_add_crater_decal(pile, 2.55, 0.03)
	for i: int in range(6):
		var chunk: MeshInstance3D = MeshInstance3D.new()
		var bm: BoxMesh = BoxMesh.new()
		bm.size = Vector3(randf_range(0.28, 0.56), randf_range(0.18, 0.42), randf_range(0.28, 0.56))
		chunk.mesh = bm
		chunk.material_override = _rubble_mat
		chunk.position = Vector3(randf_range(-0.55, 0.55), bm.size.y * 0.42, randf_range(-0.55, 0.55))
		chunk.rotation_degrees = Vector3(randf_range(-18, 18), randf_range(0, 180), randf_range(-18, 18))
		pile.add_child(chunk)

	var smoke: GPUParticles3D = GPUParticles3D.new()
	smoke.amount = 18
	smoke.lifetime = 2.6
	smoke.position = Vector3(0.0, 0.35, 0.0)
	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	pm.emission_sphere_radius = 0.42
	pm.direction = Vector3(0.1, 1.0, -0.05)
	pm.spread = 22.0
	pm.initial_velocity_min = 0.45
	pm.initial_velocity_max = 0.95
	pm.gravity = Vector3(0.0, 0.15, 0.0)
	pm.scale_min = 0.65
	pm.scale_max = 1.45
	pm.color = Color(0.16, 0.15, 0.14, 0.52)
	smoke.process_material = pm
	var qm: QuadMesh = QuadMesh.new()
	qm.size = Vector2(1.0, 1.0)
	var smat: StandardMaterial3D = StandardMaterial3D.new()
	smat.albedo_texture = _soft_puff_tex
	smat.albedo_color = Color(0.18, 0.16, 0.15, 0.42)
	smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	smat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	smat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	smat.billboard_keep_scale = true
	smat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	smoke.draw_pass_1 = qm
	smoke.material_override = smat
	smoke.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	pile.add_child(smoke)
	add_child(pile)


func _build_rubble_pile(wp: Vector3) -> void:
	var pile: Node3D = Node3D.new()
	pile.position = wp
	for i: int in range(5):
		var chunk: MeshInstance3D = MeshInstance3D.new()
		var bm: BoxMesh = BoxMesh.new()
		bm.size = Vector3(randf_range(0.32, 0.66), randf_range(0.22, 0.54), randf_range(0.32, 0.66))
		chunk.mesh = bm
		chunk.material_override = _rubble_mat
		chunk.position = Vector3(randf_range(-0.45, 0.45), bm.size.y * 0.45, randf_range(-0.45, 0.45))
		chunk.rotation_degrees = Vector3(randf_range(-18, 18), randf_range(0, 180), randf_range(-18, 18))
		pile.add_child(chunk)
	add_child(pile)


func sync_dynamic_props(engine: BattleEngine) -> void:
	if _dynamic_root == null or engine == null:
		return
	for c: Node in _dynamic_root.get_children():
		c.queue_free()

	for p_var: Variant in _pillar_nodes.keys().duplicate():
		var p: Vector2i = p_var as Vector2i
		if engine.get_tile_kind(p) != "pillar":
			destroy_pillar(p)
	for b_var: Variant in _base_nodes.keys().duplicate():
		var bp: Vector2i = b_var as Vector2i
		if not engine.active_bases.has(bp):
			destroy_base(bp)
	for obj: Dictionary in engine.objectives:
		if not bool(obj.get("completed", false)):
			continue
		var opos_v: Variant = obj.get("pos", null)
		if opos_v is Vector2i:
			var opos: Vector2i = opos_v as Vector2i
			if _objective_nodes.has(opos):
				destroy_objective(opos, str(obj.get("type", "")) == "cipher")

	# 1. Ticking Melta Bombs
	for bomb: Dictionary in engine.planted_bombs:
		var bpos: Vector2i = bomb["pos"] as Vector2i
		var wp: Vector3 = GameData.grid_to_world(bpos, engine.get_tile_elevation(bpos))
		var canister: MeshInstance3D = MeshInstance3D.new()
		var cm: CylinderMesh = CylinderMesh.new()
		cm.top_radius = 0.22
		cm.bottom_radius = 0.26
		cm.height = 0.38
		canister.mesh = cm
		var em: StandardMaterial3D = StandardMaterial3D.new()
		em.albedo_color = Color(1.0, 0.26, 0.08)
		em.emission_enabled = true
		em.emission = Color(1.0, 0.30, 0.08)
		em.emission_energy_multiplier = 3.8
		canister.material_override = em
		canister.position = wp + Vector3(0.42, 0.22, 0.42)
		_dynamic_root.add_child(canister)

	# 2. Landed Sculpted Full-3D Dark Angels Orbital Drop Pods (ZERO 2D billboard!)
	var da_green: StandardMaterial3D = StandardMaterial3D.new()
	da_green.albedo_color = Color(0.10, 0.28, 0.16)
	da_green.metallic = 0.34
	da_green.roughness = 0.46
	var beacon_amber: StandardMaterial3D = StandardMaterial3D.new()
	beacon_amber.albedo_color = Color(1.0, 0.72, 0.24)
	beacon_amber.emission_enabled = true
	beacon_amber.emission = Color(1.0, 0.68, 0.22)
	beacon_amber.emission_energy_multiplier = 2.6

	for dp: Vector2i in engine.drop_pods:
		var wp_d: Vector3 = GameData.grid_to_world(dp, engine.get_tile_elevation(dp))
		var pod: Node3D = Node3D.new()
		pod.position = wp_d
		_add_crater_decal(pod, 2.55, 0.024)

		# Pentagonal floor base
		var floor_d: MeshInstance3D = MeshInstance3D.new()
		var fdm: CylinderMesh = CylinderMesh.new()
		fdm.top_radius = 0.74
		fdm.bottom_radius = 0.80
		fdm.height = 0.14
		fdm.radial_segments = 5
		floor_d.mesh = fdm
		floor_d.material_override = _iron_mat
		floor_d.position = Vector3(0.0, 0.07, 0.0)
		pod.add_child(floor_d)

		# Glowing central harness column
		var core: MeshInstance3D = MeshInstance3D.new()
		var cm_c: CylinderMesh = CylinderMesh.new()
		cm_c.top_radius = 0.14
		cm_c.bottom_radius = 0.20
		cm_c.height = 1.48
		cm_c.radial_segments = 8
		core.mesh = cm_c
		core.material_override = beacon_amber
		core.position = Vector3(0.0, 0.80, 0.0)
		pod.add_child(core)

		# Top armored retro-cap
		var cap: MeshInstance3D = MeshInstance3D.new()
		var capm: CylinderMesh = CylinderMesh.new()
		capm.top_radius = 0.34
		capm.bottom_radius = 0.62
		capm.height = 0.42
		capm.radial_segments = 5
		cap.mesh = capm
		cap.material_override = da_green
		cap.position = Vector3(0.0, 1.66, 0.0)
		pod.add_child(cap)

		# 5 Splayed Open Landing Ramp Petals + Vertical Stabilizing Fins!
		for pi: int in range(5):
			var ang: float = float(pi) * (TAU / 5.0)
			var arm_r: Node3D = Node3D.new()
			arm_r.rotation.y = ang
			pod.add_child(arm_r)

			var petal: MeshInstance3D = MeshInstance3D.new()
			var ptm: BoxMesh = BoxMesh.new()
			ptm.size = Vector3(0.46, 0.08, 0.82)
			petal.mesh = ptm
			petal.material_override = _bridge_deck_mat
			petal.position = Vector3(0.0, 0.08, 0.94)
			petal.rotation_degrees = Vector3(6.0, 0.0, 0.0)
			arm_r.add_child(petal)

			var fin: MeshInstance3D = MeshInstance3D.new()
			var fnm: BoxMesh = BoxMesh.new()
			fnm.size = Vector3(0.14, 1.68, 0.42)
			fin.mesh = fnm
			fin.material_override = da_green
			fin.position = Vector3(0.0, 0.94, 0.56)
			fin.rotation_degrees = Vector3(-10.0, 0.0, 0.0)
			arm_r.add_child(fin)

			var gold_rib: MeshInstance3D = MeshInstance3D.new()
			var grm: BoxMesh = BoxMesh.new()
			grm.size = Vector3(0.16, 1.50, 0.08)
			gold_rib.mesh = grm
			gold_rib.material_override = _gold_mat
			gold_rib.position = Vector3(0.0, 0.94, 0.76)
			gold_rib.rotation_degrees = Vector3(-10.0, 0.0, 0.0)
			arm_r.add_child(gold_rib)

		var p_light: OmniLight3D = OmniLight3D.new()
		p_light.light_color = Color(1.0, 0.72, 0.34)
		p_light.light_energy = 1.6
		p_light.omni_range = 4.6
		p_light.shadow_enabled = false
		p_light.position = Vector3(0.0, 1.15, 0.0)
		pod.add_child(p_light)
		_dynamic_root.add_child(pod)

	# 3. Drop Beacons
	for bp_d: Vector2i in engine.drop_beacons:
		var wp_b: Vector3 = GameData.grid_to_world(bp_d, engine.get_tile_elevation(bp_d))
		var tower: MeshInstance3D = MeshInstance3D.new()
		var tm: CylinderMesh = CylinderMesh.new()
		tm.top_radius = 0.07
		tm.bottom_radius = 0.16
		tm.height = 1.25
		tower.mesh = tm
		tower.material_override = _iron_mat
		tower.position = wp_b + Vector3(0.55, 0.62, 0.55)
		_dynamic_root.add_child(tower)
		var tip: MeshInstance3D = MeshInstance3D.new()
		var sm_t: SphereMesh = SphereMesh.new()
		sm_t.radius = 0.14
		sm_t.height = 0.28
		tip.mesh = sm_t
		var bem: StandardMaterial3D = StandardMaterial3D.new()
		bem.albedo_color = Color(0.24, 0.94, 1.0)
		bem.emission_enabled = true
		bem.emission = Color(0.24, 0.94, 1.0)
		bem.emission_energy_multiplier = 4.2
		tip.material_override = bem
		tip.position = wp_b + Vector3(0.55, 1.32, 0.55)
		_dynamic_root.add_child(tip)
		_add_monument_particles(_dynamic_root, Color(0.24, 0.90, 1.0), 8, wp_b + Vector3(0.55, 1.3, 0.55))

	# 4. Volumetric Shroud Smoke Clouds (soft GPUParticles3D, NO solid SphereMesh balls!)
	for s_info: Dictionary in engine.smoke_tiles:
		var spos: Vector2i = s_info["pos"] as Vector2i
		var wp_s: Vector3 = GameData.grid_to_world(spos, engine.get_tile_elevation(spos))
		var sgp: GPUParticles3D = GPUParticles3D.new()
		sgp.amount = 14
		sgp.lifetime = 2.4
		sgp.preprocess = 1.2
		sgp.position = wp_s + Vector3(0.0, 0.65, 0.0)
		var spm: ParticleProcessMaterial = ParticleProcessMaterial.new()
		spm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
		spm.emission_box_extents = Vector3(0.75, 0.35, 0.75)
		spm.direction = Vector3(0.1, 1.0, 0.0)
		spm.spread = 35.0
		spm.initial_velocity_min = 0.20
		spm.initial_velocity_max = 0.55
		spm.gravity = Vector3(0, 0.08, 0)
		spm.scale_min = 1.25
		spm.scale_max = 2.25
		var sgrad: Gradient = Gradient.new()
		sgrad.offsets = PackedFloat32Array([0.0, 0.35, 1.0])
		sgrad.colors = PackedColorArray([
			Color(0.56, 0.64, 0.62, 0.0),
			Color(0.50, 0.58, 0.56, 0.38),
			Color(0.42, 0.48, 0.46, 0.0)
		])
		var sgtex: GradientTexture1D = GradientTexture1D.new()
		sgtex.gradient = sgrad
		spm.color_ramp = sgtex
		sgp.process_material = spm
		var sqm: QuadMesh = QuadMesh.new()
		sqm.size = Vector2(1.0, 1.0)
		var smat_p: StandardMaterial3D = StandardMaterial3D.new()
		smat_p.albedo_texture = _soft_puff_tex
		smat_p.vertex_color_use_as_albedo = true
		smat_p.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		smat_p.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		smat_p.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
		smat_p.billboard_keep_scale = true
		smat_p.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
		sgp.draw_pass_1 = sqm
		sgp.material_override = smat_p
		sgp.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_dynamic_root.add_child(sgp)


func _process(dt: float) -> void:
	_time += dt
	var i_spin: int = _spin_nodes.size() - 1
	while i_spin >= 0:
		var sn_var: Variant = _spin_nodes[i_spin]
		if not is_instance_valid(sn_var):
			_spin_nodes.remove_at(i_spin)
		else:
			(sn_var as Node3D).rotation.y += dt * 1.15
		i_spin -= 1

	var i_bob: int = _bob_nodes.size() - 1
	while i_bob >= 0:
		var b: Dictionary = _bob_nodes[i_bob]
		var bn_var: Variant = b.get("node", null)
		if not is_instance_valid(bn_var):
			_bob_nodes.remove_at(i_bob)
		else:
			(bn_var as Node3D).position.y = float(b["base_y"]) + sin(_time * 2.2 + float(b["phase"])) * 0.12
		i_bob -= 1

	var i_light: int = _flicker_lights.size() - 1
	while i_light >= 0:
		var entry: Dictionary = _flicker_lights[i_light]
		var l_var: Variant = entry.get("light", null)
		if not is_instance_valid(l_var):
			_flicker_lights.remove_at(i_light)
		else:
			var ph: float = float(entry["phase"])
			(l_var as OmniLight3D).light_energy = float(entry["base"]) * (0.86 + 0.14 * sin(_time * 7.2 + ph) + 0.08 * cos(_time * 13.5 + ph * 2.0))
		i_light -= 1
