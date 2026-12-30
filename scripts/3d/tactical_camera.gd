class_name TacticalCamera
extends Node3D

var arm_pitch: Node3D = null
var camera: Camera3D = null

var target_pivot: Vector3 = Vector3(0.0, 0.35, 0.0)
var target_yaw: float = deg_to_rad(30.0)
var target_pitch: float = deg_to_rad(-42.0)
var target_distance: float = 24.0

var _cur_pivot: Vector3 = Vector3(0.0, 0.35, 0.0)
var _cur_yaw: float = deg_to_rad(30.0)
var _cur_pitch: float = deg_to_rad(-42.0)
var _cur_distance: float = 24.0

var _shake_intensity: float = 0.0
var _shake_duration: float = 0.0
var _shake_elapsed: float = 0.0
var cinema_mode: bool = false
var _exec_serial: int = 0
var _exec_saved_active: bool = false
var _exec_saved_pivot: Vector3 = Vector3.ZERO
var _exec_saved_yaw: float = 0.0
var _exec_saved_pitch: float = 0.0
var _exec_saved_dist: float = 24.0

const MIN_PITCH_RAD: float = deg_to_rad(-72.0)
const MAX_PITCH_RAD: float = deg_to_rad(-20.0)
const MIN_DIST: float = 10.5
const MAX_DIST: float = 42.0
const PAN_LIMIT_X: float = 16.0
const PAN_LIMIT_Z: float = 12.0


func _ready() -> void:
	arm_pitch = Node3D.new()
	arm_pitch.name = "ArmPitch"
	add_child(arm_pitch)

	camera = Camera3D.new()
	camera.name = "Camera3D"
	camera.fov = 38.0
	camera.near = 0.5
	camera.far = 180.0
	camera.current = true
	arm_pitch.add_child(camera)

	snap_to_targets()


func snap_to_targets() -> void:
	_cur_pivot = target_pivot
	_cur_yaw = target_yaw
	_cur_pitch = target_pitch
	_cur_distance = target_distance
	_apply_transform(Vector3.ZERO)


func set_cinema_shot(pivot: Vector3, yaw_rad: float, pitch_rad: float, dist: float, instant: bool = false) -> void:
	cinema_mode = true
	target_pivot = pivot
	target_yaw = yaw_rad
	target_pitch = clampf(pitch_rad, deg_to_rad(-72.0), deg_to_rad(-12.0))
	target_distance = clampf(dist, 9.0, 48.0)
	if instant:
		snap_to_targets()


func reset_overview() -> void:
	cinema_mode = false
	target_pivot = Vector3(0.0, 0.35, 0.0)
	target_yaw = deg_to_rad(30.0)
	target_pitch = deg_to_rad(-42.0)
	target_distance = 24.0


func play_execution_cam(world_pos: Vector3, hold_sec: float = 1.05) -> void:
	if not _exec_saved_active:
		_exec_saved_active = true
		_exec_saved_pivot = target_pivot
		_exec_saved_yaw = target_yaw
		_exec_saved_pitch = target_pitch
		_exec_saved_dist = target_distance
	_exec_serial += 1
	var my_serial: int = _exec_serial
	target_pivot = Vector3(
		clampf(world_pos.x, -PAN_LIMIT_X, PAN_LIMIT_X),
		clampf(world_pos.y + 0.85, 0.0, 3.0),
		clampf(world_pos.z, -PAN_LIMIT_Z, PAN_LIMIT_Z)
	)
	target_pitch = deg_to_rad(-22.0)
	target_distance = 11.5
	if is_inside_tree():
		await get_tree().create_timer(hold_sec).timeout
		if my_serial == _exec_serial and _exec_saved_active:
			_exec_saved_active = false
			if cinema_mode:
				return
			target_pivot = _exec_saved_pivot
			target_yaw = _exec_saved_yaw
			target_pitch = _exec_saved_pitch
			target_distance = _exec_saved_dist


func orbit(delta_yaw: float, delta_pitch: float = 0.0) -> void:
	target_yaw += delta_yaw
	target_pitch = clampf(target_pitch + delta_pitch, MIN_PITCH_RAD, MAX_PITCH_RAD)


func pan_local(dir_2d: Vector2, dt: float, speed: float = 18.0) -> void:
	var forward: Vector3 = Vector3(-sin(_cur_yaw), 0.0, -cos(_cur_yaw))
	var right: Vector3 = Vector3(cos(_cur_yaw), 0.0, -sin(_cur_yaw))
	var move: Vector3 = (right * dir_2d.x + forward * dir_2d.y) * speed * dt
	target_pivot.x = clampf(target_pivot.x + move.x, -PAN_LIMIT_X, PAN_LIMIT_X)
	target_pivot.z = clampf(target_pivot.z + move.z, -PAN_LIMIT_Z, PAN_LIMIT_Z)


func zoom(delta: float) -> void:
	target_distance = clampf(target_distance + delta, MIN_DIST, MAX_DIST)


func focus_world(world_pos: Vector3, custom_distance: float = -1.0) -> void:
	target_pivot.x = clampf(world_pos.x, -PAN_LIMIT_X, PAN_LIMIT_X)
	target_pivot.y = clampf(world_pos.y + 0.4, 0.0, 2.6)
	target_pivot.z = clampf(world_pos.z, -PAN_LIMIT_Z, PAN_LIMIT_Z)
	if custom_distance > 0.0:
		target_distance = clampf(custom_distance, MIN_DIST, MAX_DIST)


func shake(intensity: float, duration: float) -> void:
	var cm: Node = get_node_or_null("/root/CampaignManager")
	if cm != null:
		var st: Dictionary = cm.get("settings") as Dictionary
		if st != null and not bool(st.get("camera_shake", true)):
			return
	_shake_intensity = maxf(_shake_intensity, intensity)
	_shake_duration = maxf(_shake_duration, duration)
	_shake_elapsed = 0.0


func _process(dt: float) -> void:
	var lerp_speed: float = 2.6 if cinema_mode else 8.5
	var lerp_t: float = clampf(dt * lerp_speed, 0.0, 1.0)
	_cur_pivot = _cur_pivot.lerp(target_pivot, lerp_t)
	_cur_yaw = lerp(_cur_yaw, target_yaw, lerp_t)
	_cur_pitch = lerp(_cur_pitch, target_pitch, lerp_t)
	_cur_distance = lerp(_cur_distance, target_distance, lerp_t)

	var shake_offset: Vector3 = Vector3.ZERO
	if _shake_duration > 0.0 and _shake_elapsed < _shake_duration:
		_shake_elapsed += dt
		var decay: float = 1.0 - clampf(_shake_elapsed / _shake_duration, 0.0, 1.0)
		var mag: float = _shake_intensity * decay * decay
		shake_offset = Vector3(
			randf_range(-mag, mag),
			randf_range(-mag, mag),
			randf_range(-mag * 0.6, mag * 0.6)
		)
	else:
		_shake_intensity = 0.0
		_shake_duration = 0.0

	_apply_transform(shake_offset)


func _apply_transform(shake_offset: Vector3) -> void:
	position = _cur_pivot + shake_offset
	rotation = Vector3(0.0, _cur_yaw, 0.0)
	if arm_pitch != null:
		arm_pitch.rotation = Vector3(_cur_pitch, 0.0, 0.0)
	if camera != null:
		camera.position = Vector3(0.0, 0.0, _cur_distance)


func project_to_screen(world_pos: Vector3) -> Vector2:
	if camera == null:
		return Vector2(-9999, -9999)
	if camera.is_position_behind(world_pos):
		return Vector2(-9999, -9999)
	return camera.unproject_position(world_pos)


func _intersect_ray_vertical_cylinder(ray_orig: Vector3, ray_dir: Vector3, base_center: Vector3, radius: float, height: float) -> float:
	var best_t: float = -1.0
	var ox: float = ray_orig.x - base_center.x
	var oz: float = ray_orig.z - base_center.z
	var dx: float = ray_dir.x
	var dz: float = ray_dir.z
	var y_min: float = base_center.y - 0.1
	var y_max: float = base_center.y + height
	var r2: float = radius * radius

	var a: float = dx * dx + dz * dz
	if a > 0.00001:
		var b: float = 2.0 * (ox * dx + oz * dz)
		var c: float = ox * ox + oz * oz - r2
		var disc: float = b * b - 4.0 * a * c
		if disc >= 0.0:
			var sqrt_d: float = sqrt(disc)
			var t1: float = (-b - sqrt_d) / (2.0 * a)
			var t2: float = (-b + sqrt_d) / (2.0 * a)
			for cand: float in [t1, t2]:
				if cand > 0.0:
					var hy: float = ray_orig.y + ray_dir.y * cand
					if hy >= y_min and hy <= y_max:
						if best_t < 0.0 or cand < best_t:
							best_t = cand
						break

	# Test top cap plane (steep angles looking down onto turrets/heads)
	if absf(ray_dir.y) >= 0.0001:
		var t_cap: float = (y_max - ray_orig.y) / ray_dir.y
		if t_cap > 0.0:
			var cx: float = ray_orig.x + ray_dir.x * t_cap - base_center.x
			var cz: float = ray_orig.z + ray_dir.z * t_cap - base_center.z
			if cx * cx + cz * cz <= r2:
				if best_t < 0.0 or t_cap < best_t:
					best_t = t_cap
	return best_t


func screen_to_grid(screen_pos: Vector2, map_data: Dictionary, _tile_overrides: Dictionary = {}, targets: Array[Dictionary] = []) -> Vector2i:
	if camera == null:
		return Vector2i(-1, -1)
	var ray_orig: Vector3 = camera.project_ray_origin(screen_pos)
	var ray_dir: Vector3 = camera.project_ray_normal(screen_pos)

	# Test elevated 3D target volumes (Ork Bases, Relays, Bosses, Units) before flat floor planes
	if not targets.is_empty():
		var best_t: float = 1e9
		var best_pos: Vector2i = Vector2i(-1, -1)
		for tgt: Dictionary in targets:
			var base_w: Vector3 = tgt.get("world", Vector3.ZERO) as Vector3
			var rad: float = float(tgt.get("radius", 0.8))
			var h: float = float(tgt.get("height", 2.2))
			var t_hit: float = _intersect_ray_vertical_cylinder(ray_orig, ray_dir, base_w, rad, h)
			if t_hit > 0.0 and t_hit < best_t:
				best_t = t_hit
				best_pos = tgt.get("pos", Vector2i(-1, -1)) as Vector2i
		if TacticalPathfinder.is_inside(best_pos):
			return best_pos

	# Check highest elevation tiers first so clicking raised platforms is pinpoint accurate
	for elev: int in [3, 2, 1, 0, -1]:
		var y_plane: float = float(elev) * GameData.ELEV_STEP_3D
		if absf(ray_dir.y) < 0.0001:
			continue
		var t: float = (y_plane - ray_orig.y) / ray_dir.y
		if t <= 0.0:
			continue
		var hit: Vector3 = ray_orig + ray_dir * t
		var gp: Vector2i = GameData.world_to_grid(hit)
		if TacticalPathfinder.is_inside(gp):
			var tile_elev: int = TacticalPathfinder.get_elevation(map_data, gp)
			if tile_elev == elev:
				return gp

	# Fallback to ground plane y = 0
	if absf(ray_dir.y) >= 0.0001:
		var t0: float = -ray_orig.y / ray_dir.y
		if t0 > 0.0:
			var gp0: Vector2i = GameData.world_to_grid(ray_orig + ray_dir * t0)
			if TacticalPathfinder.is_inside(gp0):
				return gp0
	return Vector2i(-1, -1)
