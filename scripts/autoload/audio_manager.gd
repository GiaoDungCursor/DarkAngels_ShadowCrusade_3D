extends Node

const AUDIO_PATHS: Dictionary = {
	"ambient_menu": "res://assets/audio/ambient_menu.wav",
	"ambient_battle": "res://assets/audio/ambient_battle.wav",
	"sfx_ui_click": "res://assets/audio/sfx_ui_click.wav",
	"sfx_move": "res://assets/audio/sfx_move.wav",
	"sfx_bolter": "res://assets/audio/sfx_bolter.wav",
	"sfx_plasma": "res://assets/audio/sfx_plasma.wav",
	"sfx_melee": "res://assets/audio/sfx_melee.wav",
	"sfx_explosion": "res://assets/audio/sfx_explosion.wav",
	"sfx_orbital_drop": "res://assets/audio/sfx_orbital_drop.wav",
	"sfx_heal": "res://assets/audio/sfx_heal.wav",
	"sfx_psychic": "res://assets/audio/sfx_psychic.wav",
	"sfx_turn_horn": "res://assets/audio/sfx_turn_horn.wav",
	"sfx_victory": "res://assets/audio/sfx_victory.wav",
	"sfx_defeat": "res://assets/audio/sfx_defeat.wav"
}

const SFX_POOL_SIZE: int = 6

var _streams: Dictionary = {}
var _bgm_player: AudioStreamPlayer
var _sfx_pool: Array[AudioStreamPlayer] = []
var _next_sfx_idx: int = 0

var _master_volume: float = 0.85
var _bgm_volume: float = 0.65
var _sfx_volume: float = 0.90
var _muted: bool = false
var _current_bgm_key: String = ""
var _web_audio_unlocked: bool = false


func _ready() -> void:
	_load_all_streams()
	_setup_players()
	_connect_campaign_manager()
	apply_settings()


func _input(event: InputEvent) -> void:
	if not OS.has_feature("web") or _web_audio_unlocked:
		return
	var is_gesture: bool = (event is InputEventMouseButton and (event as InputEventMouseButton).pressed) or (event is InputEventKey and (event as InputEventKey).pressed and not (event as InputEventKey).echo)
	if not is_gesture:
		return
	_web_audio_unlocked = true
	if not _current_bgm_key.is_empty() and _bgm_player != null and _streams.has(_current_bgm_key):
		var pos_sec: float = _bgm_player.get_playback_position()
		_bgm_player.stream = _streams[_current_bgm_key] as AudioStream
		_update_volumes()
		_bgm_player.play(pos_sec)


func _load_all_streams() -> void:
	_streams.clear()
	for key_var: Variant in AUDIO_PATHS.keys():
		var key: String = str(key_var)
		var path: String = str(AUDIO_PATHS[key])
		if ResourceLoader.exists(path):
			var stream: AudioStream = load(path) as AudioStream
			if stream != null:
				if stream is AudioStreamWAV and (key == "ambient_menu" or key == "ambient_battle"):
					var wav: AudioStreamWAV = stream as AudioStreamWAV
					wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
					wav.loop_begin = 0
					if wav.mix_rate > 0:
						var approx_bytes_per_sample: int = 2
						if wav.format == AudioStreamWAV.FORMAT_8_BITS:
							approx_bytes_per_sample = 1
						var channels: int = 2 if wav.stereo else 1
						if wav.data.size() > 0:
							wav.loop_end = int(wav.data.size() / (approx_bytes_per_sample * channels))
				_streams[key] = stream
		else:
			push_warning("AudioManager: Missing audio stream at %s" % path)


func _setup_players() -> void:
	_bgm_player = AudioStreamPlayer.new()
	_bgm_player.name = "BgmPlayer"
	_bgm_player.finished.connect(_on_bgm_finished)
	add_child(_bgm_player)

	_sfx_pool.clear()
	for i: int in range(SFX_POOL_SIZE):
		var player: AudioStreamPlayer = AudioStreamPlayer.new()
		player.name = "SfxPlayer_%d" % i
		add_child(player)
		_sfx_pool.append(player)


func _connect_campaign_manager() -> void:
	var cm: Node = _get_campaign_manager()
	if cm != null and cm.has_signal("settings_changed"):
		if not cm.settings_changed.is_connected(apply_settings):
			cm.settings_changed.connect(apply_settings)


func _get_campaign_manager() -> Node:
	if is_inside_tree() and has_node("/root/CampaignManager"):
		return get_node("/root/CampaignManager")
	var tree: SceneTree = Engine.get_main_loop() as SceneTree
	if tree != null and tree.root != null and tree.root.has_node("CampaignManager"):
		return tree.root.get_node("CampaignManager")
	return null


func apply_settings() -> void:
	var cm: Node = _get_campaign_manager()
	if cm != null:
		var s: Dictionary = cm.get("settings") as Dictionary if cm.get("settings") is Dictionary else {}
		_master_volume = clampf(float(s.get("master_volume", 0.85)), 0.0, 1.0)
		_bgm_volume = clampf(float(s.get("bgm_volume", 0.65)), 0.0, 1.0)
		_sfx_volume = clampf(float(s.get("sfx_volume", 0.90)), 0.0, 1.0)
		_muted = bool(s.get("muted", false))
	_update_volumes()


func _update_volumes() -> void:
	if _bgm_player != null:
		var bgm_lin: float = 0.0 if _muted else (_master_volume * _bgm_volume)
		_bgm_player.volume_db = -80.0 if bgm_lin <= 0.001 else linear_to_db(bgm_lin)
	var sfx_lin: float = 0.0 if _muted else (_master_volume * _sfx_volume)
	var sfx_db: float = -80.0 if sfx_lin <= 0.001 else linear_to_db(sfx_lin)
	for player: AudioStreamPlayer in _sfx_pool:
		player.volume_db = sfx_db


func _on_bgm_finished() -> void:
	if not _current_bgm_key.is_empty() and _streams.has(_current_bgm_key):
		_bgm_player.play()


func _play_bgm(key: String) -> void:
	if _current_bgm_key == key and _bgm_player != null and _bgm_player.playing:
		return
	if not _streams.has(key) or _bgm_player == null:
		return
	_current_bgm_key = key
	_bgm_player.stream = _streams[key] as AudioStream
	_update_volumes()
	_bgm_player.play()


func _play_sfx(key: String, volume_scale: float = 1.0, pitch_jitter: float = 0.04) -> void:
	if _muted or not _streams.has(key) or _sfx_pool.is_empty():
		return
	var lin: float = _master_volume * _sfx_volume * volume_scale
	if lin <= 0.001:
		return
	var player: AudioStreamPlayer = _sfx_pool[_next_sfx_idx]
	_next_sfx_idx = (_next_sfx_idx + 1) % _sfx_pool.size()
	player.stream = _streams[key] as AudioStream
	player.volume_db = linear_to_db(clampf(lin, 0.001, 1.5))
	player.pitch_scale = randf_range(1.0 - pitch_jitter, 1.0 + pitch_jitter) if pitch_jitter > 0.0 else 1.0
	player.play()


func play_menu_music() -> void:
	_play_bgm("ambient_menu")


func play_battle_music() -> void:
	_play_bgm("ambient_battle")


func stop_music() -> void:
	_current_bgm_key = ""
	if _bgm_player != null:
		_bgm_player.stop()


func play_click() -> void:
	_play_sfx("sfx_ui_click", 0.72, 0.03)


func play_deny() -> void:
	if _muted or not _streams.has("sfx_ui_click") or _sfx_pool.is_empty():
		return
	var lin: float = _master_volume * _sfx_volume * 0.65
	if lin <= 0.001:
		return
	var player: AudioStreamPlayer = _sfx_pool[_next_sfx_idx]
	_next_sfx_idx = (_next_sfx_idx + 1) % _sfx_pool.size()
	player.stream = _streams["sfx_ui_click"] as AudioStream
	player.volume_db = linear_to_db(clampf(lin, 0.001, 1.5))
	player.pitch_scale = 0.58
	player.play()


func play_move() -> void:
	_play_sfx("sfx_move", 0.80, 0.06)


func play_bolter() -> void:
	_play_sfx("sfx_bolter", 0.95, 0.07)


func play_plasma() -> void:
	_play_sfx("sfx_plasma", 0.95, 0.05)


func play_melee() -> void:
	_play_sfx("sfx_melee", 0.95, 0.06)


func play_explosion() -> void:
	_play_sfx("sfx_explosion", 1.0, 0.05)


func play_orbital_drop() -> void:
	_play_sfx("sfx_orbital_drop", 1.05, 0.03)


func play_heal() -> void:
	_play_sfx("sfx_heal", 0.85, 0.03)


func play_psychic() -> void:
	_play_sfx("sfx_psychic", 0.92, 0.05)


func play_turn_horn() -> void:
	_play_sfx("sfx_turn_horn", 0.90, 0.01)


func play_victory() -> void:
	_play_sfx("sfx_victory", 1.0, 0.0)


func play_defeat() -> void:
	_play_sfx("sfx_defeat", 1.0, 0.0)
