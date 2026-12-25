class_name TacticalCamera
extends Node3D

var arm_pitch: Node3D = null
var camera: Camera3D = null

var target_pivot: Vector3 = Vector3(0.0, 0.35, 0.0)
var target_yaw: float = deg_to_rad(30.0)
var target_pitch: float = deg_to_rad(-44.0)
var target_distance: float = 38.0

var _cur_pivot: Vector3 = Vector3(0.0, 0.35, 0.0)
var _cur_yaw: float = deg_to_rad(30.0)
var _cur_pitch: float = deg_to_rad(-44.0)
var _cur_distance: float = 38.0

var _shake_intensity: float = 0.0
var _shake_duration: float = 0.0
var _shake_elapsed: float = 0.0

const MIN_PITCH_RAD: float = deg_to_rad(-72.0)
const MAX_PITCH_RAD: float = deg_to_rad(-24.0)
const MIN_DIST: float = 12.0
const MAX_DIST: float = 48.0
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


func reset_overview() -> void:
	target_pivot = Vector3(0.0, 0.35, 0.0)
	target_yaw = deg_to_rad(30.0)
	target_pitch = deg_to_rad(-44.0)
	target_distance = 38.0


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
	var lerp_t: float = clampf(dt * 8.5, 0.0, 1.0)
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


func screen_to_grid(screen_pos: Vector2, map_data: Dictionary, _tile_overrides: Dictionary) -> Vector2i:
	if camera == null:
		return Vector2i(-1, -1)
	var ray_orig: Vector3 = camera.project_ray_origin(screen_pos)
	var ray_dir: Vector3 = camera.project_ray_normal(screen_pos)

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
