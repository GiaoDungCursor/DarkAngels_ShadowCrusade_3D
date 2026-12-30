class_name UnitActor3D
extends Node3D

var unit_id: String = ""
var unit_kind: String = ""
var is_hero: bool = true
var is_boss: bool = false
var grid_pos: Vector2i = Vector2i.ZERO
var is_moving: bool = false
var rig: Dictionary = {}

var _body_pivot: Node3D = null
var _model_root: Node3D = null
var _select_ring: MeshInstance3D = null
var _stun_halo: Node3D = null
var _anim_player: AnimationPlayer = null
var _anim_map: Dictionary = {}
var _hit_meshes: Array = []

var _pelvis: Node3D = null
var _torso: Node3D = null
var _head: Node3D = null
var _left_arm: Node3D = null
var _right_arm: Node3D = null
var _left_leg: Node3D = null
var _right_leg: Node3D = null
var _cape: Node3D = null
var _pelvis_base_y: float = 0.85

var _base_left_arm_rot: Vector3 = Vector3.ZERO
var _base_right_arm_rot: Vector3 = Vector3.ZERO
var _base_torso_rot: Vector3 = Vector3.ZERO

var _desired_face_world_dir: Vector3 = Vector3(1, 0, 0)
var _selected: bool = false
var _hovered: bool = false
var _stunned: bool = false
var _overwatching: bool = false
var _melee_alt_next: bool = false
var _dead: bool = false
var _action_anim_busy: bool = false
var _anim_serial: int = 0
var _action_tween: Tween = null
var _time: float = 0.0
var _stride_phase: float = 0.0
var _phase_offset: float = 0.0
var _flash_timer: float = 0.0
var _target_h: float = 2.10

var _flash_overlay_mat: StandardMaterial3D = null
var _hover_overlay_mat: StandardMaterial3D = null
var _rim_overlay_mat: ShaderMaterial = null


func build(data: Dictionary, hero_flag: bool) -> void:
	unit_id = str(data.get("uid", data.get("id", "")))
	unit_kind = str(data.get("id", data.get("kind", "")))
	is_hero = hero_flag
	is_boss = bool(data.get("is_boss", false))
	_phase_offset = float(abs(unit_id.hash()) % 100) * 0.0628
	_desired_face_world_dir = Vector3(1, 0, 0) if is_hero else Vector3(-1, 0, 0)

	rig = UnitMeshBuilder.build_unit(data, hero_flag)
	var root_node: Node3D = rig.get("root") as Node3D
	if root_node != null:
		add_child(root_node)

	_body_pivot = rig.get("body_pivot") as Node3D
	_model_root = rig.get("model_root") as Node3D
	_select_ring = rig.get("select_ring") as MeshInstance3D
	_stun_halo = rig.get("stun_halo") as Node3D
	_anim_player = rig.get("anim_player") as AnimationPlayer
	_anim_map = rig.get("anim_map", {}) as Dictionary
	_hit_meshes = rig.get("hit_meshes", []) as Array
	_target_h = float(rig.get("target_h", 2.85 if is_boss else (2.10 if is_hero else 1.95)))

	var joints: Dictionary = rig.get("joints", {}) as Dictionary
	_pelvis = joints.get("pelvis") as Node3D
	_torso = joints.get("torso") as Node3D
	_head = joints.get("head") as Node3D
	_left_arm = joints.get("left_arm") as Node3D
	_right_arm = joints.get("right_arm") as Node3D
	_left_leg = joints.get("left_leg") as Node3D
	_right_leg = joints.get("right_leg") as Node3D
	_cape = joints.get("cape") as Node3D
	_pelvis_base_y = float(joints.get("pelvis_base_y", 0.85))
	if _left_arm != null:
		_base_left_arm_rot = _left_arm.rotation
	if _right_arm != null:
		_base_right_arm_rot = _right_arm.rotation
	if _torso != null:
		_base_torso_rot = _torso.rotation

	_flash_overlay_mat = StandardMaterial3D.new()
	_flash_overlay_mat.albedo_color = Color(1.0, 0.94, 0.80, 0.65)
	_flash_overlay_mat.emission_enabled = true
	_flash_overlay_mat.emission = Color(1.0, 0.90, 0.72)
	_flash_overlay_mat.emission_energy_multiplier = 2.6
	_flash_overlay_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_flash_overlay_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED

	_hover_overlay_mat = StandardMaterial3D.new()
	_hover_overlay_mat.albedo_color = Color(1.0, 0.84, 0.28, 0.16)
	_hover_overlay_mat.emission_enabled = true
	_hover_overlay_mat.emission = Color(1.0, 0.84, 0.28) if is_hero else Color(1.0, 0.26, 0.18)
	_hover_overlay_mat.emission_energy_multiplier = 0.85
	_hover_overlay_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_hover_overlay_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED

	if ResourceLoader.exists("res://shaders/fresnel_rim.gdshader"):
		var rim_sh: Shader = load("res://shaders/fresnel_rim.gdshader") as Shader
		if rim_sh != null:
			_rim_overlay_mat = ShaderMaterial.new()
			_rim_overlay_mat.shader = rim_sh
			if is_hero:
				_rim_overlay_mat.set_shader_parameter("rim_color", Color(0.36, 0.90, 1.0, 1.0))
				_rim_overlay_mat.set_shader_parameter("rim_strength", 0.24)
			else:
				_rim_overlay_mat.set_shader_parameter("rim_color", Color(0.85, 1.0, 0.35, 1.0) if not is_boss else Color(1.0, 0.42, 0.24, 1.0))
				_rim_overlay_mat.set_shader_parameter("rim_strength", 0.16 if not is_boss else 0.22)
			_rim_overlay_mat.set_shader_parameter("rim_power", 3.2)

	if _anim_player != null and _anim_map.has("idle"):
		_play_clip(str(_anim_map["idle"]), 0.0, true)

	if _model_root != null:
		_model_root.rotation.y = atan2(_desired_face_world_dir.x, _desired_face_world_dir.z)
	_refresh_overlay_mat()


func set_selected(selected: bool) -> void:
	if _selected == selected:
		return
	_selected = selected
	if _select_ring != null:
		_select_ring.visible = selected
	# Master rigs may provide a readied stance. It keeps the selected marine
	# alert while preserving a neutral idle for the rest of the squad.
	if _anim_player != null and not _dead and not is_moving and not _action_anim_busy and not _stunned:
		_resume_locomotion_clip(0.16)


func set_hovered(hovered: bool) -> void:
	if _hovered == hovered:
		return
	_hovered = hovered
	_refresh_overlay_mat()


func set_overwatching(active: bool) -> void:
	if _overwatching == active:
		return
	_overwatching = active
	if _anim_player != null and not _dead and not is_moving and not _action_anim_busy and not _stunned:
		_resume_locomotion_clip(0.14)


func set_stunned(stunned: bool) -> void:
	if _stunned == stunned:
		return
	_stunned = stunned
	if _stun_halo != null:
		_stun_halo.visible = stunned
	if _anim_player != null and not _dead and not is_moving and not _action_anim_busy:
		_anim_serial += 1
		if stunned and _anim_map.has("stun"):
			_play_clip(str(_anim_map["stun"]), 0.14, true)
		elif not stunned and _anim_map.has("idle"):
			_play_clip(str(_anim_map["idle"]), 0.16, true)
	if _hover_overlay_mat != null and not is_hero:
		var col: Color = Color(1.0, 0.80, 0.16) if stunned else Color(1.0, 0.26, 0.18)
		_hover_overlay_mat.emission = col
		_hover_overlay_mat.albedo_color = Color(col.r, col.g, col.b, 0.26 if stunned else 0.16)
	_refresh_overlay_mat()


func _refresh_overlay_mat() -> void:
	var ov: Material = null
	if _flash_timer > 0.0:
		ov = _flash_overlay_mat
	elif _hovered and not _dead:
		ov = _hover_overlay_mat
	elif not _dead and _rim_overlay_mat != null:
		ov = _rim_overlay_mat
	for mi_var: Variant in _hit_meshes:
		var mi: MeshInstance3D = mi_var as MeshInstance3D
		if mi != null and is_instance_valid(mi):
			mi.material_overlay = ov


func set_grid_position_immediate(pos: Vector2i, elev: int) -> void:
	grid_pos = pos
	var target: Vector3 = GameData.grid_to_world(pos, elev)
	if is_inside_tree():
		global_position = target
	else:
		position = target


func face_grid_dir(dir: Vector2i) -> void:
	if dir == Vector2i.ZERO:
		return
	_desired_face_world_dir = Vector3(float(dir.x), 0.0, float(dir.y)).normalized()


func face_world_dir(dir: Vector3) -> void:
	var flat: Vector3 = Vector3(dir.x, 0.0, dir.z)
	if flat.length_squared() < 0.0001:
		return
	_desired_face_world_dir = flat.normalized()
	if _model_root != null:
		_model_root.rotation.y = atan2(_desired_face_world_dir.x, _desired_face_world_dir.z)


func face_world(target_world: Vector3) -> void:
	var origin: Vector3 = global_position if is_inside_tree() else position
	var d: Vector3 = target_world - origin
	d.y = 0.0
	if d.length_squared() < 0.0001:
		return
	face_world_dir(d)


func get_head_world_pos() -> Vector3:
	var h: float = _target_h + (0.04 if _stunned else 0.30)
	if is_inside_tree():
		return global_position + Vector3(0.0, h, 0.0)
	return position + Vector3(0.0, h, 0.0)


func get_muzzle_world_pos() -> Vector3:
	var origin: Vector3 = global_position if is_inside_tree() else position
	return origin + _desired_face_world_dir * 0.72 + Vector3(0.0, _target_h * 0.70, 0.0)


func _process(dt: float) -> void:
	if _dead:
		return
	_time += dt

	if _model_root != null:
		var target_yaw: float = atan2(_desired_face_world_dir.x, _desired_face_world_dir.z)
		_model_root.rotation.y = lerp_angle(_model_root.rotation.y, target_yaw, clampf(dt * 12.0, 0.0, 1.0))

	if _select_ring != null and _selected:
		_select_ring.rotation.y += dt * 1.4
		var p: float = 0.96 + 0.04 * sin(_time * 4.2)
		_select_ring.scale = Vector3(p, 1.0, p)

	if _stun_halo != null and _stunned:
		_stun_halo.rotation.y += dt * 2.4
		_stun_halo.position.y = _target_h + 0.08 + sin(_time * 4.0) * 0.06

	if _flash_timer > 0.0:
		_flash_timer = maxf(0.0, _flash_timer - dt)
		if _flash_timer <= 0.0:
			_refresh_overlay_mat()

	if _pelvis != null and not _action_anim_busy:
		if is_moving:
			_stride_phase += dt * 14.0
			var sw: float = sin(_stride_phase)
			if _left_leg != null:
				_left_leg.rotation.x = sw * 0.56
			if _right_leg != null:
				_right_leg.rotation.x = -sw * 0.56
			if _left_arm != null:
				_left_arm.rotation.x = _base_left_arm_rot.x - sw * 0.30
			if _right_arm != null:
				_right_arm.rotation.x = _base_right_arm_rot.x + sw * 0.24
			_pelvis.position.y = _pelvis_base_y + absf(cos(_stride_phase)) * 0.065
			if _torso != null:
				_torso.rotation.x = _base_torso_rot.x + 0.10
		elif _stunned:
			# Iconic Chaos Gate kneeling Stunned pose!
			_pelvis.position.y = lerpf(_pelvis.position.y, _pelvis_base_y - 0.32, clampf(dt * 8.0, 0.0, 1.0))
			if _torso != null:
				_torso.rotation.x = lerpf(_torso.rotation.x, _base_torso_rot.x + 0.44, clampf(dt * 8.0, 0.0, 1.0))
			if _head != null:
				_head.rotation.x = lerpf(_head.rotation.x, 0.38, clampf(dt * 8.0, 0.0, 1.0))
			if _left_arm != null:
				_left_arm.rotation.x = lerpf(_left_arm.rotation.x, 0.25, clampf(dt * 8.0, 0.0, 1.0))
			if _right_arm != null:
				_right_arm.rotation.x = lerpf(_right_arm.rotation.x, 0.25, clampf(dt * 8.0, 0.0, 1.0))
		else:
			# Gentle idle breathing & weapon sway
			var br: float = sin(_time * 2.4 + _phase_offset)
			_pelvis.position.y = lerpf(_pelvis.position.y, _pelvis_base_y + br * 0.025, clampf(dt * 7.0, 0.0, 1.0))
			if _left_leg != null:
				_left_leg.rotation.x = lerpf(_left_leg.rotation.x, 0.0, clampf(dt * 8.0, 0.0, 1.0))
			if _right_leg != null:
				_right_leg.rotation.x = lerpf(_right_leg.rotation.x, 0.0, clampf(dt * 8.0, 0.0, 1.0))
			if _torso != null:
				_torso.rotation.x = lerpf(_torso.rotation.x, _base_torso_rot.x + br * 0.025, clampf(dt * 7.0, 0.0, 1.0))
			if _head != null:
				_head.rotation.x = lerpf(_head.rotation.x, br * 0.02, clampf(dt * 7.0, 0.0, 1.0))
				_head.rotation.y = sin(_time * 1.1 + _phase_offset) * 0.09
			if _left_arm != null:
				_left_arm.rotation.x = lerpf(_left_arm.rotation.x, _base_left_arm_rot.x + br * 0.03, clampf(dt * 7.0, 0.0, 1.0))
			if _right_arm != null:
				_right_arm.rotation.x = lerpf(_right_arm.rotation.x, _base_right_arm_rot.x - br * 0.03, clampf(dt * 7.0, 0.0, 1.0))

		if _cape != null:
			_cape.rotation.x = 0.08 + (0.28 if is_moving else 0.0) + sin(_time * 3.0 + _phase_offset) * 0.07


func walk_path(path: Array, map_data: Dictionary) -> void:
	if path.size() <= 1 or _dead:
		return
	if _action_tween != null and _action_tween.is_valid():
		_action_tween.kill()
		_action_tween = null
	_action_anim_busy = false
	if _body_pivot != null:
		_body_pivot.position = Vector3(0.0, UnitMeshBuilder.BASE_TOP_Y, 0.0)
	is_moving = true
	_anim_serial += 1
	if _anim_player != null:
		var loco_key: String = "run" if (path.size() >= 3 and _anim_map.has("run")) else "walk"
		if _anim_map.has(loco_key):
			_play_clip(str(_anim_map[loco_key]), 0.12, true, 1.25)

	for i: int in range(1, path.size()):
		if not is_inside_tree() or _dead:
			break
		var prev_p: Vector2i = path[i - 1] as Vector2i
		var next_p: Vector2i = path[i] as Vector2i
		var start_w: Vector3 = global_position
		var end_w: Vector3 = GameData.grid_to_world(next_p, TacticalPathfinder.get_elevation(map_data, next_p))
		face_grid_dir(next_p - prev_p)

		var am: Node = get_node_or_null("/root/AudioManager")
		if am != null and am.has_method("play_move"):
			am.call("play_move")

		var step_elev_diff: float = absf(end_w.y - start_w.y)
		var hop_h: float = 0.15 if (_anim_player == null or step_elev_diff >= 0.05) else 0.0
		var dur: float = 0.20
		var elapsed: float = 0.0
		while elapsed < dur and is_inside_tree() and not _dead:
			elapsed += get_process_delta_time()
			var t: float = clampf(elapsed / dur, 0.0, 1.0)
			var pos_w: Vector3 = start_w.lerp(end_w, t)
			pos_w.y += sin(t * PI) * hop_h
			global_position = pos_w
			await get_tree().process_frame
		grid_pos = next_p
		if is_inside_tree():
			global_position = end_w

	is_moving = false
	_anim_serial += 1
	if not _dead:
		_resume_locomotion_clip(0.14)


func _flat_dir_to(target_world: Vector3) -> Vector3:
	var origin: Vector3 = global_position if is_inside_tree() else position
	var dir: Vector3 = target_world - origin
	dir.y = 0.0
	if dir.length_squared() < 0.001:
		return _desired_face_world_dir
	return dir.normalized()


func _kill_action_tween() -> void:
	if _action_tween != null and _action_tween.is_valid():
		_action_tween.kill()
	_action_tween = null


func _resume_locomotion_clip(blend: float = 0.14) -> void:
	if _anim_player == null or _dead:
		return
	var resume_key: String = "idle"
	if _stunned and _anim_map.has("stun"):
		resume_key = "stun"
	elif _overwatching and _anim_map.has("overwatch"):
		resume_key = "overwatch"
	elif _selected and _anim_map.has("idle_combat"):
		resume_key = "idle_combat"
	if _anim_map.has(resume_key):
		_play_clip(str(_anim_map[resume_key]), blend, true, 1.0)
	elif _anim_map.has("idle"):
		_play_clip(str(_anim_map["idle"]), blend, true, 1.0)


func _on_one_shot_timer_done(serial: int) -> void:
	if serial != _anim_serial or _dead or is_moving or _action_anim_busy:
		return
	_resume_locomotion_clip(0.14)


func _play_one_shot_clip(clip_key: String, fallback_key: String, blend: float = 0.06) -> float:
	var clip_name: String = str(_anim_map.get(clip_key, ""))
	if clip_name.is_empty() and not fallback_key.is_empty():
		clip_name = str(_anim_map.get(fallback_key, ""))
	if clip_name.is_empty() and not fallback_key.is_empty():
		clip_name = str(_anim_map.get("attack", ""))
	if _anim_player != null and clip_name != "" and _anim_player.has_animation(clip_name):
		_play_clip(clip_name, blend, false)
		var anim: Animation = _anim_player.get_animation(clip_name)
		var dur: float = clampf(anim.length if anim != null else 0.5, 0.35, 1.35)
		_anim_serial += 1
		var serial: int = _anim_serial
		if is_inside_tree():
			get_tree().create_timer(dur).timeout.connect(_on_one_shot_timer_done.bind(serial))
		return dur
	return 0.0


func _finish_action_anim(serial: int) -> void:
	if serial != _anim_serial:
		return
	_action_anim_busy = false
	if not _dead and not is_moving:
		_resume_locomotion_clip(0.16)


func play_shoot_anim(target_world: Vector3) -> void:
	if _dead or not is_inside_tree() or _body_pivot == null:
		return
	face_world(target_world)
	_kill_action_tween()
	_action_anim_busy = true
	var dur: float = _play_one_shot_clip("shoot", "attack", 0.06)
	if dur <= 0.0:
		_anim_serial += 1
		dur = 0.34
	var serial: int = _anim_serial
	var hold_dur: float = maxf(dur, 0.28)
	var dir: Vector3 = _flat_dir_to(target_world)
	var use_proc: bool = (_anim_player == null)

	var tw: Tween = create_tween()
	_action_tween = tw
	tw.set_parallel(true)
	tw.tween_property(_body_pivot, "position", Vector3(-dir.x * 0.06, UnitMeshBuilder.BASE_TOP_Y, -dir.z * 0.06), 0.07)
	if use_proc and _right_arm != null:
		tw.tween_property(_right_arm, "rotation:x", _base_right_arm_rot.x - 0.32, 0.07)
	tw.chain().tween_property(_body_pivot, "position", Vector3(0.0, UnitMeshBuilder.BASE_TOP_Y, 0.0), 0.16)
	if use_proc and _right_arm != null:
		tw.parallel().tween_property(_right_arm, "rotation:x", _base_right_arm_rot.x, 0.16)
	var remaining: float = maxf(0.0, hold_dur - 0.23)
	if remaining > 0.0:
		tw.chain().tween_interval(remaining)
	tw.chain().tween_callback(_finish_action_anim.bind(serial))


func play_melee_anim(target_world: Vector3) -> void:
	if _dead or not is_inside_tree() or _body_pivot == null:
		return
	face_world(target_world)
	_kill_action_tween()
	_action_anim_busy = true
	var clip_key: String = "melee"
	if _anim_map.has("melee_alt"):
		if _melee_alt_next:
			clip_key = "melee_alt"
		_melee_alt_next = not _melee_alt_next
	var dur: float = _play_one_shot_clip(clip_key, "attack", 0.06)
	if dur <= 0.0:
		_anim_serial += 1
		dur = 0.42
	var serial: int = _anim_serial
	var hold_dur: float = maxf(dur, 0.42)
	var dir: Vector3 = _flat_dir_to(target_world)
	var use_proc: bool = (_anim_player == null)
	var is_v2_lunge: bool = _anim_map.has("idle_combat")
	var lunge_dist: float = 0.16 if is_v2_lunge else 0.42
	var lunge_hop: float = 0.0 if is_v2_lunge else 0.06

	var tw: Tween = create_tween()
	_action_tween = tw
	tw.set_parallel(true)
	tw.tween_property(_body_pivot, "position", Vector3(dir.x * lunge_dist, UnitMeshBuilder.BASE_TOP_Y + lunge_hop, dir.z * lunge_dist), 0.14)
	if use_proc and _right_arm != null:
		tw.tween_property(_right_arm, "rotation:x", _base_right_arm_rot.x - 1.35, 0.12)
	if use_proc and _torso != null:
		tw.tween_property(_torso, "rotation:y", -0.35, 0.12)
	tw.chain().tween_property(_body_pivot, "position", Vector3(0.0, UnitMeshBuilder.BASE_TOP_Y, 0.0), 0.24)
	if use_proc and _right_arm != null:
		tw.parallel().tween_property(_right_arm, "rotation:x", _base_right_arm_rot.x, 0.24)
	if use_proc and _torso != null:
		tw.parallel().tween_property(_torso, "rotation:y", 0.0, 0.24)
	var remaining: float = maxf(0.0, hold_dur - 0.38)
	if remaining > 0.0:
		tw.chain().tween_interval(remaining)
	tw.chain().tween_callback(_finish_action_anim.bind(serial))


func play_attack_anim(target_world: Vector3, is_melee: bool) -> void:
	if is_melee:
		play_melee_anim(target_world)
	else:
		play_shoot_anim(target_world)


func play_overwatch_anim() -> void:
	if _dead or _anim_player == null:
		return
	var clip_name: String = str(_anim_map.get("overwatch", _anim_map.get("idle_combat", _anim_map.get("idle", ""))))
	if not clip_name.is_empty() and _anim_player.has_animation(clip_name):
		_anim_serial += 1
		_play_clip(clip_name, 0.12, true)


func play_victory_anim() -> void:
	if _dead:
		return
	_play_one_shot_clip("victory", "idle_combat", 0.12)


func play_reload_anim() -> void:
	if _dead or not _anim_map.has("reload"):
		return
	_play_one_shot_clip("reload", "idle_combat", 0.10)


func play_land_anim() -> void:
	if _dead or not _anim_map.has("land"):
		return
	_play_one_shot_clip("land", "idle_combat", 0.04)


func play_execute_anim(target_world: Vector3) -> void:
	if _dead or not is_inside_tree() or _body_pivot == null:
		return
	face_world(target_world)
	_kill_action_tween()
	_action_anim_busy = true
	var dur: float = _play_one_shot_clip("execute", "melee", 0.06)
	if dur <= 0.0:
		_anim_serial += 1
		dur = 0.62
	var serial: int = _anim_serial
	var hold_dur: float = maxf(dur, 0.62)
	var dir: Vector3 = _flat_dir_to(target_world)
	var use_proc: bool = (_anim_player == null)
	var is_v2_leap: bool = _anim_map.has("idle_combat")
	var leap_h: float = 0.06 if is_v2_leap else 0.34
	var leap_fwd: float = 0.24 if is_v2_leap else 0.65

	var tw: Tween = create_tween()
	_action_tween = tw
	# Heroic windup + leap cleave + follow-through!
	if use_proc and _right_arm != null:
		tw.tween_property(_right_arm, "rotation:x", -2.2, 0.14)
		tw.parallel().tween_property(_body_pivot, "position:y", UnitMeshBuilder.BASE_TOP_Y + leap_h, 0.14)
	else:
		tw.tween_property(_body_pivot, "position:y", UnitMeshBuilder.BASE_TOP_Y + leap_h, 0.14)
	tw.chain().tween_property(_body_pivot, "position", Vector3(dir.x * leap_fwd, UnitMeshBuilder.BASE_TOP_Y + 0.02, dir.z * leap_fwd), 0.12)
	if use_proc and _right_arm != null:
		tw.parallel().tween_property(_right_arm, "rotation:x", 0.55, 0.12)
	if use_proc and _torso != null:
		tw.parallel().tween_property(_torso, "rotation:x", 0.34, 0.12)
	tw.chain().tween_interval(0.08)
	tw.chain().tween_property(_body_pivot, "position", Vector3(0.0, UnitMeshBuilder.BASE_TOP_Y, 0.0), 0.22)
	if use_proc and _right_arm != null:
		tw.parallel().tween_property(_right_arm, "rotation:x", _base_right_arm_rot.x, 0.22)
	if use_proc and _torso != null:
		tw.parallel().tween_property(_torso, "rotation:x", _base_torso_rot.x, 0.22)
	var remaining: float = maxf(0.0, hold_dur - 0.56)
	if remaining > 0.0:
		tw.chain().tween_interval(remaining)
	tw.chain().tween_callback(_finish_action_anim.bind(serial))


func play_cast_anim(target_world: Vector3) -> void:
	if _dead or not is_inside_tree() or _body_pivot == null:
		return
	face_world(target_world)
	_kill_action_tween()
	_action_anim_busy = true
	var dur: float = _play_one_shot_clip("cast", "shoot", 0.06)
	if dur <= 0.0:
		_anim_serial += 1
		dur = 0.45
	var serial: int = _anim_serial
	var hold_dur: float = maxf(dur, 0.45)
	var use_proc: bool = (_anim_player == null)

	var tw: Tween = create_tween()
	_action_tween = tw
	tw.set_parallel(true)
	tw.tween_property(_body_pivot, "position:y", UnitMeshBuilder.BASE_TOP_Y + 0.08, 0.16)
	if use_proc and _left_arm != null:
		tw.tween_property(_left_arm, "rotation:x", _base_left_arm_rot.x - 0.75, 0.16)
	if use_proc and _right_arm != null:
		tw.tween_property(_right_arm, "rotation:x", _base_right_arm_rot.x - 0.75, 0.16)
	tw.chain().tween_property(_body_pivot, "position:y", UnitMeshBuilder.BASE_TOP_Y, 0.24)
	if use_proc and _left_arm != null:
		tw.parallel().tween_property(_left_arm, "rotation:x", _base_left_arm_rot.x, 0.24)
	if use_proc and _right_arm != null:
		tw.parallel().tween_property(_right_arm, "rotation:x", _base_right_arm_rot.x, 0.24)
	var remaining: float = maxf(0.0, hold_dur - 0.40)
	if remaining > 0.0:
		tw.chain().tween_interval(remaining)
	tw.chain().tween_callback(_finish_action_anim.bind(serial))


func play_hit_flash() -> void:
	if _dead:
		return
	_flash_timer = 0.14
	_refresh_overlay_mat()
	if not _action_anim_busy:
		_play_one_shot_clip("hit", "", 0.06)
		if _body_pivot != null:
			var tw: Tween = create_tween()
			tw.tween_property(_body_pivot, "position:x", 0.12, 0.05)
			tw.tween_property(_body_pivot, "position:x", -0.09, 0.05)
			tw.tween_property(_body_pivot, "position:x", 0.0, 0.06)


func play_death_anim() -> void:
	if _dead:
		return
	_dead = true
	_anim_serial += 1
	_kill_action_tween()
	if _select_ring != null:
		_select_ring.visible = false
	if _stun_halo != null:
		_stun_halo.visible = false
	if _anim_player != null and _anim_map.has("death"):
		var clip_name: String = str(_anim_map["death"])
		if _anim_map.has("death_fall") and (abs(unit_id.hash()) + int(_time * 10.0)) % 2 == 1:
			clip_name = str(_anim_map["death_fall"])
		_play_clip(clip_name, 0.10, false)
		var anim: Animation = _anim_player.get_animation(clip_name)
		var clip_len: float = clampf(anim.length if anim != null else 0.8, 0.35, 2.50)
		var tw_d: Tween = create_tween()
		tw_d.tween_interval(clip_len + 0.30)
		if _body_pivot != null:
			tw_d.tween_property(_body_pivot, "position:y", UnitMeshBuilder.BASE_TOP_Y - 0.14, 0.25)
		tw_d.tween_callback(queue_free)
		return
	var tw: Tween = create_tween()
	tw.set_parallel(true)
	if _body_pivot != null:
		tw.tween_property(_body_pivot, "rotation:x", -1.42, 0.48).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		tw.tween_property(_body_pivot, "position:y", UnitMeshBuilder.BASE_TOP_Y - 0.16, 0.48)
		tw.tween_property(_body_pivot, "scale", Vector3(0.85, 0.85, 0.85), 0.56).set_delay(0.18)
	tw.chain().tween_callback(queue_free)


func _play_clip(clip_name: String, blend: float, loop: bool, speed: float = 1.0) -> void:
	if _anim_player == null or not _anim_player.has_animation(clip_name):
		return
	var anim: Animation = _anim_player.get_animation(clip_name)
	if anim != null:
		anim.loop_mode = Animation.LOOP_LINEAR if loop else Animation.LOOP_NONE
	_anim_player.speed_scale = speed
	if not loop and _anim_player.current_animation == clip_name:
		_anim_player.seek(0.0, true)
	_anim_player.play(clip_name, blend)
