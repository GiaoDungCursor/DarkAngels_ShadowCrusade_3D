extends CanvasLayer

const TIPS: Array[String] = [
	"TIP: All player shots hit 100%! Cover reduces damage instead of causing misses.",
	"TIP: Break an enemy's amber Stun bar, then click them to EXECUTE (+1 Squad AP!).",
	"TIP: High Ground grants +15% DMG, +10% CRIT, and +1 Weapon Range.",
	"TIP: Use Force Strike [K] (1 CP) for +12 DMG and +2 Stun on your next attack.",
	"TIP: Triggering a new enemy pod refills your entire squad's AP back to 3/3!",
	"TIP: Aegis Shield [T] bolsters your front-line heroes before enemy salvos."
]

var _root: Control = null
var _title_lbl: Label = null
var _status_lbl: Label = null
var _tip_lbl: Label = null
var _bar: ProgressBar = null
var _pct_lbl: Label = null
var _fade_tween: Tween = null
var _is_transitioning: bool = false
var _holding_for_scene: bool = false
var _tip_index: int = 0


func _init() -> void:
	layer = 100


func _ready() -> void:
	_build_ui()
	_root.visible = false
	_root.modulate.a = 0.0


func _build_ui() -> void:
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(_root)

	var bg: ColorRect = ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.color = Color(0.02, 0.04, 0.05, 0.98)
	_root.add_child(bg)

	var center: CenterContainer = CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.add_child(center)

	var card: PanelContainer = PanelContainer.new()
	card.custom_minimum_size = Vector2(540, 0)
	var csb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, GothicStyle.ICE_CYAN_BRIGHT, 0.95, 12, 2)
	csb.content_margin_left = 28
	csb.content_margin_right = 28
	csb.content_margin_top = 24
	csb.content_margin_bottom = 22
	card.add_theme_stylebox_override("panel", csb)
	center.add_child(card)

	var v: VBoxContainer = VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	card.add_child(v)

	var sub: Label = Label.new()
	sub.text = "DARK ANGELS • SHADOW CRUSADE"
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	sub.add_theme_font_override("font", GothicStyle.get_ui_font())
	sub.add_theme_font_size_override("font_size", 10)
	sub.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
	v.add_child(sub)

	_title_lbl = Label.new()
	_title_lbl.text = "ORBITAL INSERTION"
	_title_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_title_lbl.add_theme_font_override("font", GothicStyle.get_header_font())
	_title_lbl.add_theme_font_size_override("font_size", 22)
	_title_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	v.add_child(_title_lbl)

	v.add_child(GothicStyle.make_divider(GothicStyle.ICE_CYAN, 1))

	var bar_row: HBoxContainer = HBoxContainer.new()
	bar_row.add_theme_constant_override("separation", 10)
	v.add_child(bar_row)

	_bar = ProgressBar.new()
	_bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_bar.custom_minimum_size = Vector2(0, 12)
	_bar.show_percentage = false
	_bar.min_value = 0.0
	_bar.max_value = 100.0
	_bar.value = 0.0
	var bg_sb: StyleBoxFlat = StyleBoxFlat.new()
	bg_sb.bg_color = Color(0.05, 0.11, 0.15, 0.96)
	bg_sb.border_color = Color(0.18, 0.56, 0.72, 0.80)
	bg_sb.set_border_width_all(1)
	bg_sb.set_corner_radius_all(2)
	var fg_sb: StyleBoxFlat = StyleBoxFlat.new()
	fg_sb.bg_color = GothicStyle.ICE_CYAN_BRIGHT
	fg_sb.set_corner_radius_all(2)
	_bar.add_theme_stylebox_override("background", bg_sb)
	_bar.add_theme_stylebox_override("fill", fg_sb)
	bar_row.add_child(_bar)

	_pct_lbl = Label.new()
	_pct_lbl.text = "0%"
	_pct_lbl.custom_minimum_size = Vector2(44, 0)
	_pct_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_pct_lbl.add_theme_font_override("font", GothicStyle.get_header_font())
	_pct_lbl.add_theme_font_size_override("font_size", 12)
	_pct_lbl.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
	bar_row.add_child(_pct_lbl)

	_status_lbl = Label.new()
	_status_lbl.text = "Preparing tactical augurs..."
	_status_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_status_lbl.add_theme_font_size_override("font_size", 11)
	_status_lbl.add_theme_color_override("font_color", Color(0.84, 0.94, 0.98))
	v.add_child(_status_lbl)

	_tip_lbl = Label.new()
	_tip_lbl.text = TIPS[0]
	_tip_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_tip_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_tip_lbl.add_theme_font_size_override("font_size", 10)
	_tip_lbl.add_theme_color_override("font_color", GothicStyle.MUTED.lightened(0.2))
	v.add_child(_tip_lbl)


func is_busy() -> bool:
	return _is_transitioning or _holding_for_scene


func set_progress(pct: float, status_text: String = "") -> void:
	var clamped: float = clampf(pct, 0.0, 100.0)
	if _bar != null:
		_bar.value = clamped
	if _pct_lbl != null:
		_pct_lbl.text = "%d%%" % int(round(clamped))
	if not status_text.is_empty() and _status_lbl != null:
		_status_lbl.text = status_text


func finish_transition() -> void:
	if not _holding_for_scene and not _root.visible:
		return
	set_progress(100.0, "Deployment ready.")
	_holding_for_scene = false
	_is_transitioning = false
	if _root != null:
		_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if _fade_tween != null and _fade_tween.is_valid():
		_fade_tween.kill()
	_fade_tween = create_tween()
	_fade_tween.tween_property(_root, "modulate:a", 0.0, 0.14)
	_fade_tween.tween_callback(func() -> void:
		if _root != null:
			_root.visible = false
			_root.mouse_filter = Control.MOUSE_FILTER_STOP
	)


func transition_to_scene(scene_path: String, title: String = "LOADING OPERATION...", hold_until_ready: bool = false) -> void:
	if _is_transitioning:
		return
	_is_transitioning = true
	_holding_for_scene = hold_until_ready
	_tip_index = (_tip_index + 1) % TIPS.size()
	_title_lbl.text = title.to_upper()
	_tip_lbl.text = TIPS[_tip_index]
	set_progress(6.0, "Establishing orbital link...")

	if _fade_tween != null and _fade_tween.is_valid():
		_fade_tween.kill()
	_root.visible = true
	_root.modulate.a = 0.0
	_fade_tween = create_tween()
	_fade_tween.tween_property(_root, "modulate:a", 1.0, 0.16)
	await _fade_tween.finished
	if not is_inside_tree():
		_is_transitioning = false
		_holding_for_scene = false
		return

	# Yield two frames so the OS window paints the loading screen before loading begins
	await get_tree().process_frame
	await get_tree().process_frame

	# Single-threaded WebGL2 export: load directly without threaded polling loop
	if OS.has_feature("web") and not OS.has_feature("threads"):
		var web_packed: PackedScene = load(scene_path) as PackedScene
		var web_err: Error = get_tree().change_scene_to_packed(web_packed) if web_packed != null else get_tree().change_scene_to_file(scene_path)
		if web_err != OK:
			push_warning("SceneTransition: web switch failed for %s (err=%d)" % [scene_path, web_err])
			finish_transition()
			return
		if not hold_until_ready:
			await get_tree().process_frame
			await get_tree().process_frame
			finish_transition()
		return

	var req_err: Error = ResourceLoader.load_threaded_request(scene_path)
	if req_err != OK:
		var fb_packed: PackedScene = load(scene_path) as PackedScene
		var fb_err: Error = get_tree().change_scene_to_packed(fb_packed) if fb_packed != null else get_tree().change_scene_to_file(scene_path)
		if fb_err != OK:
			push_warning("SceneTransition: fallback switch failed for %s (err=%d)" % [scene_path, fb_err])
			finish_transition()
			return
		if not hold_until_ready:
			await get_tree().process_frame
			finish_transition()
		return

	var progress_arr: Array = [0.0]
	var loaded_packed: PackedScene = null
	var max_pct: float = 38.0 if hold_until_ready else 96.0
	var poll_frames: int = 0
	while is_inside_tree() and poll_frames < 300:
		poll_frames += 1
		var st: ResourceLoader.ThreadLoadStatus = ResourceLoader.load_threaded_get_status(scene_path, progress_arr)
		var raw_p: float = float(progress_arr[0]) if progress_arr.size() > 0 else 0.0
		set_progress(lerpf(8.0, max_pct, raw_p), "Streaming sector geometry...")
		if st == ResourceLoader.THREAD_LOAD_LOADED:
			loaded_packed = ResourceLoader.load_threaded_get(scene_path) as PackedScene
			break
		elif st == ResourceLoader.THREAD_LOAD_FAILED or st == ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
			push_warning("SceneTransition: threaded load failed for %s" % scene_path)
			break
		await get_tree().process_frame
	if poll_frames >= 300 and loaded_packed == null:
		push_warning("SceneTransition: threaded load timed out for %s, falling back to direct load" % scene_path)
		loaded_packed = load(scene_path) as PackedScene

	if not is_inside_tree():
		_is_transitioning = false
		_holding_for_scene = false
		return

	var change_err: Error = get_tree().change_scene_to_packed(loaded_packed) if loaded_packed != null else get_tree().change_scene_to_file(scene_path)
	if change_err != OK:
		push_warning("SceneTransition: failed to switch to %s (err=%d)" % [scene_path, change_err])
		finish_transition()
		return

	if not hold_until_ready:
		await get_tree().process_frame
		await get_tree().process_frame
		finish_transition()
