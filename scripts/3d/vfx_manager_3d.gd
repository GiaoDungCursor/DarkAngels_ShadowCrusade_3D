class_name VfxManager3D
extends Node3D

var _beam_shader: Shader = null
var _crater_tex: Texture2D = null
var _soft_glow_tex: Texture2D = null
var camera_rig: TacticalCamera = null


func _ready() -> void:
	if ResourceLoader.exists("res://shaders/energy_beam.gdshader"):
		_beam_shader = load("res://shaders/energy_beam.gdshader") as Shader
	if ResourceLoader.exists("res://assets/textures/crater_decal.png"):
		_crater_tex = load("res://assets/textures/crater_decal.png") as Texture2D
	_soft_glow_tex = _build_soft_radial_texture(64)


static func _build_soft_radial_texture(size: int) -> Texture2D:
	var img: Image = Image.create(size, size, false, Image.FORMAT_RGBA8)
	var half: float = float(size) * 0.5
	for y: int in range(size):
		for x: int in range(size):
			var dx: float = (float(x) + 0.5 - half) / half
			var dy: float = (float(y) + 0.5 - half) / half
			var d: float = clampf(sqrt(dx * dx + dy * dy), 0.0, 1.0)
			var a: float = pow(1.0 - d, 2.2)
			img.set_pixel(x, y, Color(1.0, 1.0, 1.0, a))
	return ImageTexture.create_from_image(img)


func _spawn_particle_burst(
	pos: Vector3,
	color: Color,
	amount: int,
	speed_min: float,
	speed_max: float,
	lifetime: float,
	scale_min: float,
	scale_max: float,
	gravity: Vector3,
	additive: bool = true,
	spread: float = 180.0,
	direction: Vector3 = Vector3.UP,
	radius: float = 0.25
) -> void:
	var gp: GPUParticles3D = GPUParticles3D.new()
	gp.position = pos
	gp.one_shot = true
	gp.explosiveness = 0.92
	gp.amount = amount
	gp.lifetime = lifetime

	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	pm.emission_sphere_radius = radius
	pm.direction = direction
	pm.spread = spread
	pm.initial_velocity_min = speed_min
	pm.initial_velocity_max = speed_max
	pm.gravity = gravity
	pm.damping_min = 1.4
	pm.damping_max = 3.0
	pm.scale_min = scale_min
	pm.scale_max = scale_max
	pm.color = color
	var grad: Gradient = Gradient.new()
	grad.offsets = PackedFloat32Array([0.0, 0.28, 1.0])
	grad.colors = PackedColorArray([
		Color(color.r, color.g, color.b, 0.95),
		Color(color.r, color.g, color.b, 0.72),
		Color(color.r * 0.5, color.g * 0.5, color.b * 0.5, 0.0)
	])
	var gtex: GradientTexture1D = GradientTexture1D.new()
	gtex.gradient = grad
	pm.color_ramp = gtex
	gp.process_material = pm

	var qm: QuadMesh = QuadMesh.new()
	qm.size = Vector2(1.0, 1.0)
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_texture = _soft_glow_tex
	mat.albedo_color = Color.WHITE
	mat.vertex_color_use_as_albedo = true
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mat.billboard_keep_scale = true
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD if additive else BaseMaterial3D.BLEND_MODE_MIX
	mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	gp.draw_pass_1 = qm
	gp.material_override = mat
	gp.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(gp)
	gp.emitting = true

	var tw: Tween = create_tween()
	tw.tween_interval(lifetime + 0.35)
	tw.tween_callback(gp.queue_free)


static func _build_slash_arc_mesh(radius: float = 1.05, width: float = 0.24, arc_rad: float = 2.25, segs: int = 18) -> ArrayMesh:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var half_arc: float = arc_rad * 0.5
	for i: int in range(segs):
		var t0: float = float(i) / float(segs)
		var t1: float = float(i + 1) / float(segs)
		var a0: float = -half_arc + t0 * arc_rad
		var a1: float = -half_arc + t1 * arc_rad
		var w0: float = width * sin(t0 * PI)
		var w1: float = width * sin(t1 * PI)
		var p0_in: Vector3 = Vector3(sin(a0) * (radius - w0 * 0.5), 0.0, -cos(a0) * (radius - w0 * 0.5))
		var p0_out: Vector3 = Vector3(sin(a0) * (radius + w0 * 0.5), 0.0, -cos(a0) * (radius + w0 * 0.5))
		var p1_in: Vector3 = Vector3(sin(a1) * (radius - w1 * 0.5), 0.0, -cos(a1) * (radius - w1 * 0.5))
		var p1_out: Vector3 = Vector3(sin(a1) * (radius + w1 * 0.5), 0.0, -cos(a1) * (radius + w1 * 0.5))
		st.set_normal(Vector3.UP)
		st.add_vertex(p0_in)
		st.set_normal(Vector3.UP)
		st.add_vertex(p1_out)
		st.set_normal(Vector3.UP)
		st.add_vertex(p0_out)
		st.set_normal(Vector3.UP)
		st.add_vertex(p0_in)
		st.set_normal(Vector3.UP)
		st.add_vertex(p1_in)
		st.set_normal(Vector3.UP)
		st.add_vertex(p1_out)
	return st.commit()


func spawn_melee_slash(from_w: Vector3, to_w: Vector3, color: Color = Color(1.0, 0.84, 0.32)) -> void:
	var dir: Vector3 = to_w - from_w
	dir.y = 0.0
	if dir.length_squared() < 0.001:
		dir = Vector3(1.0, 0.0, 0.0)
	else:
		dir = dir.normalized()
	var impact_mid: Vector3 = from_w.lerp(to_w, 0.58) + Vector3(0.0, 1.15, 0.0)

	var pivot: Node3D = Node3D.new()
	pivot.look_at_from_position(impact_mid, impact_mid + dir, Vector3.UP)
	add_child(pivot)

	var sweep: Node3D = Node3D.new()
	sweep.rotation_degrees = Vector3(0.0, -36.0, -28.0)
	pivot.add_child(sweep)

	var arc_mesh: ArrayMesh = _build_slash_arc_mesh(1.12, 0.30, 2.35, 18)
	var arc: MeshInstance3D = MeshInstance3D.new()
	arc.mesh = arc_mesh
	var mat: StandardMaterial3D = _emissive(color, 5.2)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	mat.albedo_color = Color(color.r, color.g, color.b, 0.95)
	arc.material_override = mat
	arc.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sweep.add_child(arc)

	var core_arc: MeshInstance3D = MeshInstance3D.new()
	core_arc.mesh = _build_slash_arc_mesh(1.08, 0.12, 2.05, 16)
	var core_mat: StandardMaterial3D = _emissive(Color(1.0, 0.97, 0.88), 7.2)
	core_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	core_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	core_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	core_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	core_mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	core_mat.albedo_color = Color(1.0, 0.97, 0.88, 0.98)
	core_arc.material_override = core_mat
	core_arc.position = Vector3(0.0, 0.02, 0.0)
	core_arc.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sweep.add_child(core_arc)

	_spawn_particle_burst(impact_mid, color, 20, 2.2, 5.6, 0.42, 0.16, 0.36, Vector3(0.0, -4.0, 0.0), true, 95.0, dir, 0.22)
	_spawn_particle_burst(impact_mid, Color(1.0, 0.96, 0.82), 10, 1.4, 3.8, 0.26, 0.20, 0.42, Vector3.ZERO, true, 140.0, Vector3.UP, 0.16)
	_spawn_flash_light(impact_mid, color, 6.2, 7.8, 0.24)

	var tw: Tween = create_tween()
	tw.set_parallel(true)
	tw.tween_property(sweep, "rotation_degrees:y", 42.0, 0.26).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tw.tween_property(sweep, "scale", Vector3(1.26, 1.0, 1.26), 0.34).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.tween_property(mat, "albedo_color:a", 0.0, 0.24).set_delay(0.18)
	tw.tween_property(core_mat, "albedo_color:a", 0.0, 0.20).set_delay(0.14)
	tw.chain().tween_callback(pivot.queue_free)


func spawn_bolter_burst(from_w: Vector3, to_w: Vector3, color: Color = Color(1.0, 0.80, 0.30), muzzle_world: Vector3 = Vector3.INF) -> void:
	var start: Vector3 = muzzle_world if muzzle_world.is_finite() else (from_w + Vector3(0, 1.25, 0))
	var end: Vector3 = to_w + Vector3(0, 1.15, 0)
	for i: int in range(3):
		var tracer: MeshInstance3D = MeshInstance3D.new()
		var bm: BoxMesh = BoxMesh.new()
		bm.size = Vector3(0.08, 0.08, 1.05)
		tracer.mesh = bm
		tracer.material_override = _emissive(color, 4.8)
		tracer.position = start
		tracer.look_at_from_position(start, end, Vector3.UP)
		add_child(tracer)
		var tw: Tween = create_tween()
		tw.tween_property(tracer, "position", end + Vector3(randf_range(-0.18, 0.18), randf_range(-0.12, 0.12), randf_range(-0.18, 0.18)), 0.13).set_delay(float(i) * 0.045)
		tw.tween_callback(tracer.queue_free)
	_spawn_flash_light(start, color, 4.5, 5.8, 0.12)
	_spawn_particle_burst(start, color, 10, 0.8, 2.2, 0.22, 0.24, 0.45, Vector3.ZERO, true, 35.0, (end - start).normalized(), 0.08)
	_spawn_particle_burst(end, color, 14, 1.6, 4.0, 0.36, 0.18, 0.36, Vector3(0, -3.5, 0), true, 120.0, Vector3.UP, 0.14)
	_spawn_particle_burst(end, Color(0.26, 0.24, 0.22), 6, 0.6, 1.6, 0.65, 0.45, 0.90, Vector3(0, 0.4, 0), false, 90.0, Vector3.UP, 0.22)


func spawn_plasma_blast(from_w: Vector3, to_w: Vector3, color: Color = Color(0.24, 0.94, 1.0), is_aoe: bool = false, muzzle_world: Vector3 = Vector3.INF) -> void:
	var start: Vector3 = muzzle_world if muzzle_world.is_finite() else (from_w + Vector3(0, 1.25, 0))
	var end: Vector3 = to_w + Vector3(0, 1.05, 0)
	_spawn_flash_light(start, color, 4.6, 6.2, 0.16)
	_spawn_particle_burst(start, color, 10, 0.8, 2.2, 0.24, 0.22, 0.42, Vector3.ZERO, true, 40.0, (end - start).normalized(), 0.08)

	var orb: MeshInstance3D = MeshInstance3D.new()
	var sm: SphereMesh = SphereMesh.new()
	sm.radius = 0.26 if is_aoe else 0.19
	sm.height = sm.radius * 2.0
	orb.mesh = sm
	orb.material_override = _emissive(color, 5.6)
	orb.position = start
	add_child(orb)

	var flight: Tween = create_tween()
	flight.tween_property(orb, "position", end, 0.23).set_trans(Tween.TRANS_QUAD)
	flight.tween_callback(func() -> void:
		orb.queue_free()
		_spawn_expanding_ring(end, 3.2 if is_aoe else 1.7, color, 0.44)
		_spawn_particle_burst(end, color, 28 if is_aoe else 18, 2.0, 5.8 if is_aoe else 3.8, 0.55, 0.38 if is_aoe else 0.26, 0.92 if is_aoe else 0.60, Vector3(0, -1.2, 0), true, 180.0, Vector3.UP, 0.24)
		_spawn_particle_burst(end, Color(0.95, 0.99, 1.0), 10, 0.5, 2.2, 0.28, 0.65 if is_aoe else 0.45, 1.25 if is_aoe else 0.85, Vector3.ZERO, true, 180.0, Vector3.UP, 0.18)
		_spawn_particle_burst(end, Color(0.18, 0.22, 0.26), 12 if is_aoe else 6, 0.8, 2.2, 1.05, 0.65, 1.35, Vector3(0, 0.8, 0), false, 80.0, Vector3.UP, 0.35)
		_spawn_flash_light(end, color, 8.2 if is_aoe else 4.8, 10.0, 0.36)
		_spawn_crater(to_w, 2.6 if is_aoe else 1.4)
		if camera_rig != null:
			camera_rig.shake(0.32 if is_aoe else 0.16, 0.24)
	)


func spawn_orbital_lance(target_w: Vector3, color: Color = Color(1.0, 0.86, 0.38)) -> void:
	# Outer crackling energy_beam shader cylinder
	var pillar: MeshInstance3D = MeshInstance3D.new()
	var cm: CylinderMesh = CylinderMesh.new()
	cm.top_radius = 1.18
	cm.bottom_radius = 1.38
	cm.height = 36.0
	cm.radial_segments = 18
	pillar.mesh = cm
	if _beam_shader != null:
		var sm: ShaderMaterial = ShaderMaterial.new()
		sm.shader = _beam_shader
		sm.set_shader_parameter("beam_color", color)
		sm.set_shader_parameter("intensity", 5.2)
		sm.set_shader_parameter("scroll_speed", 8.5)
		sm.set_shader_parameter("fade_alpha", 1.0)
		pillar.material_override = sm
	else:
		pillar.material_override = _emissive(color, 5.2)
	pillar.position = target_w + Vector3(0, 18.0, 0)
	pillar.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(pillar)

	# Inner searing white-gold core beam
	var core: MeshInstance3D = MeshInstance3D.new()
	var ccm: CylinderMesh = CylinderMesh.new()
	ccm.top_radius = 0.36
	ccm.bottom_radius = 0.44
	ccm.height = 36.0
	ccm.radial_segments = 12
	core.mesh = ccm
	core.material_override = _emissive(Color(1.0, 0.98, 0.90), 7.5)
	core.position = target_w + Vector3(0, 18.0, 0)
	core.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(core)

	_spawn_flash_light(target_w + Vector3(0, 2.8, 0), color, 12.0, 18.0, 0.90)
	_spawn_expanding_ring(target_w + Vector3(0, 0.22, 0), 5.8, color, 0.78)
	_spawn_expanding_ring(target_w + Vector3(0, 0.42, 0), 3.6, Color(1.0, 0.96, 0.80), 0.50)
	_spawn_particle_burst(target_w + Vector3(0, 0.8, 0), color, 42, 2.5, 8.2, 1.15, 0.28, 0.72, Vector3(0, 2.0, 0), true, 130.0, Vector3.UP, 0.85)
	_spawn_particle_burst(target_w + Vector3(0, 0.6, 0), Color(0.20, 0.16, 0.14), 18, 1.2, 3.6, 1.60, 0.95, 2.05, Vector3(0, 1.1, 0), false, 80.0, Vector3.UP, 0.95)
	_spawn_crater(target_w, 3.8)
	if camera_rig != null:
		camera_rig.shake(0.62, 0.52)

	var tw: Tween = create_tween()
	tw.set_parallel(true)
	tw.tween_property(pillar, "scale", Vector3(1.28, 1.0, 1.28), 0.18)
	tw.tween_property(pillar, "scale", Vector3(0.04, 1.0, 0.04), 0.95).set_delay(0.50)
	tw.tween_property(core, "scale", Vector3(0.04, 1.0, 0.04), 0.72).set_delay(0.32)
	tw.chain().tween_callback(func() -> void:
		pillar.queue_free()
		core.queue_free()
	)


func spawn_drop_pod(target_w: Vector3) -> void:
	var meteor: Node3D = Node3D.new()
	meteor.position = target_w + Vector3(0, 28.0, 0)
	var hull: MeshInstance3D = MeshInstance3D.new()
	var cm: CylinderMesh = CylinderMesh.new()
	cm.top_radius = 0.45
	cm.bottom_radius = 0.78
	cm.height = 1.9
	cm.radial_segments = 5
	hull.mesh = cm
	hull.material_override = _emissive(Color(1.0, 0.58, 0.16), 4.0)
	meteor.add_child(hull)
	add_child(meteor)

	var tw: Tween = create_tween()
	tw.tween_property(meteor, "position", target_w + Vector3(0, 0.8, 0), 0.36).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_callback(func() -> void:
		meteor.queue_free()
		_spawn_expanding_ring(target_w + Vector3(0, 0.18, 0), 4.8, Color(1.0, 0.62, 0.18), 0.60)
		_spawn_particle_burst(target_w + Vector3(0, 0.5, 0), Color(1.0, 0.55, 0.16), 34, 2.8, 7.2, 0.78, 0.35, 0.88, Vector3(0, -3.0, 0), true, 120.0, Vector3.UP, 0.55)
		_spawn_particle_burst(target_w + Vector3(0, 0.4, 0), Color(0.24, 0.22, 0.20), 22, 1.4, 4.4, 1.45, 0.85, 1.90, Vector3(0, 0.6, 0), false, 100.0, Vector3.UP, 0.65)
		_spawn_flash_light(target_w + Vector3(0, 1.8, 0), Color(1.0, 0.54, 0.14), 9.0, 13.0, 0.48)
		_spawn_crater(target_w, 3.0)
		if camera_rig != null:
			camera_rig.shake(0.56, 0.42)
	)


func spawn_heal_beam(target_w: Vector3, color: Color = Color(0.24, 1.0, 0.56)) -> void:
	var cyl: MeshInstance3D = MeshInstance3D.new()
	var cm: CylinderMesh = CylinderMesh.new()
	cm.top_radius = 0.68
	cm.bottom_radius = 0.78
	cm.height = 3.8
	cyl.mesh = cm
	var mat: StandardMaterial3D = _emissive(color, 1.55)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color.a = 0.22
	cyl.material_override = mat
	cyl.position = target_w + Vector3(0, 1.9, 0)
	cyl.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(cyl)
	_spawn_particle_burst(target_w + Vector3(0, 0.4, 0), color, 22, 1.0, 2.8, 0.92, 0.18, 0.42, Vector3(0, 1.8, 0), true, 40.0, Vector3.UP, 0.58)
	_spawn_flash_light(target_w + Vector3(0, 1.4, 0), color, 4.2, 6.2, 0.5)
	var tw: Tween = create_tween()
	tw.tween_property(cyl, "scale", Vector3(0.05, 1.35, 0.05), 0.62)
	tw.tween_callback(cyl.queue_free)


func spawn_psychic_wave(target_w: Vector3, color: Color = Color(0.68, 0.34, 1.0)) -> void:
	_spawn_expanding_ring(target_w + Vector3(0, 0.45, 0), 4.2, color, 0.58)
	_spawn_particle_burst(target_w + Vector3(0, 1.1, 0), color, 26, 1.6, 4.6, 0.68, 0.24, 0.58, Vector3(0, 1.2, 0), true, 160.0, Vector3.UP, 0.35)
	_spawn_flash_light(target_w + Vector3(0, 1.5, 0), color, 5.8, 8.5, 0.45)


func spawn_thermal_vent(target_w: Vector3) -> void:
	_spawn_expanding_ring(target_w + Vector3(0, 0.35, 0), 4.4, Color(1.0, 0.48, 0.14), 0.52)
	_spawn_particle_burst(target_w + Vector3(0, 0.7, 0), Color(1.0, 0.46, 0.12), 30, 2.4, 6.0, 0.62, 0.38, 0.90, Vector3(0, 0.8, 0), true, 165.0, Vector3.UP, 0.38)
	_spawn_flash_light(target_w + Vector3(0, 1.2, 0), Color(1.0, 0.45, 0.10), 6.5, 9.0, 0.34)
	if camera_rig != null:
		camera_rig.shake(0.28, 0.24)


func spawn_explosion(target_w: Vector3, color: Color = Color(1.0, 0.44, 0.10), big: bool = false) -> void:
	_spawn_expanding_ring(target_w + Vector3(0, 0.22, 0), 5.2 if big else 3.0, color, 0.56)
	_spawn_particle_burst(target_w + Vector3(0, 0.75, 0), color, 38 if big else 22, 2.2, 6.8 if big else 4.2, 0.68, 0.48 if big else 0.32, 1.25 if big else 0.82, Vector3(0, 0.5, 0), true, 180.0, Vector3.UP, 0.42)
	_spawn_particle_burst(target_w + Vector3(0, 0.95, 0), Color(1.0, 0.92, 0.62), 14 if big else 8, 2.8, 7.6 if big else 5.2, 0.48, 0.16, 0.34, Vector3(0, -5.0, 0), true, 160.0, Vector3.UP, 0.25)
	_spawn_particle_burst(target_w + Vector3(0, 0.7, 0), Color(0.20, 0.18, 0.16), 20 if big else 10, 0.8, 3.0, 1.45, 0.85 if big else 0.55, 1.95 if big else 1.25, Vector3(0, 0.9, 0), false, 95.0, Vector3.UP, 0.48)
	_spawn_flash_light(target_w + Vector3(0, 1.6, 0), color, 9.5 if big else 5.8, 12.5, 0.44)
	_spawn_crater(target_w, 3.2 if big else 1.8)
	if camera_rig != null:
		camera_rig.shake(0.50 if big else 0.28, 0.38 if big else 0.24)


func _spawn_expanding_ring(pos: Vector3, max_radius: float, color: Color, dur: float) -> void:
	var mi: MeshInstance3D = MeshInstance3D.new()
	var tm: TorusMesh = TorusMesh.new()
	tm.inner_radius = 0.78
	tm.outer_radius = 1.0
	mi.mesh = tm
	var mat: StandardMaterial3D = _emissive(color, 4.0)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color.a = 0.88
	mi.material_override = mat
	mi.position = pos
	mi.scale = Vector3(0.3, 0.35, 0.3)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	var tw: Tween = create_tween()
	tw.set_parallel(true)
	tw.tween_property(mi, "scale", Vector3(max_radius, 0.35, max_radius), dur).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tw.tween_property(mat, "albedo_color:a", 0.0, dur)
	tw.chain().tween_callback(mi.queue_free)


func _spawn_flash_light(pos: Vector3, color: Color, energy: float, rng: float, dur: float) -> void:
	var l: OmniLight3D = OmniLight3D.new()
	l.light_color = color
	l.light_energy = energy
	l.omni_range = rng
	l.shadow_enabled = false
	l.position = pos
	add_child(l)
	var tw: Tween = create_tween()
	tw.tween_property(l, "light_energy", 0.0, dur)
	tw.tween_callback(l.queue_free)


func _spawn_crater(world_pos: Vector3, size_m: float) -> void:
	if _crater_tex == null:
		return
	var dec: MeshInstance3D = MeshInstance3D.new()
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(size_m, size_m)
	dec.mesh = pm
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_texture = _crater_tex
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.roughness = 0.94
	mat.albedo_color = Color(1, 1, 1, 0.82)
	mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	dec.material_override = mat
	dec.position = world_pos + Vector3(0, 0.036, 0)
	dec.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(dec)
	var tw: Tween = create_tween()
	tw.tween_property(mat, "albedo_color:a", 0.0, 4.0).set_delay(6.0)
	tw.tween_callback(dec.queue_free)


func _emissive(color: Color, energy: float) -> StandardMaterial3D:
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_color = color
	mat.emission_enabled = true
	mat.emission = color
	mat.emission_energy_multiplier = energy
	return mat
