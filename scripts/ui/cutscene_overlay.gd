class_name CutsceneOverlay
extends CanvasLayer

signal skip_requested

var _root: Control
var _top_bar: ColorRect
var _bot_bar: ColorRect
var _title_wrap: CenterContainer
var _title_panel: PanelContainer
var _title_lbl: Label
var _sub_lbl: Label
var _portrait_frame: PanelContainer
var _portrait_rect: TextureRect
var _speaker_lbl: Label
var _role_lbl: Label
var _dialogue_lbl: Label
var _skip_btn: Button
var _type_tween: Tween = null
var _bar_tween: Tween = null
var _active: bool = false

const BAR_HEIGHT: float = 96.0


func _init() -> void:
	layer = 55
	visible = false


func _ready() -> void:
	_build_ui()


func _build_ui() -> void:
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_root)

	# Top Letterbox bar
	_top_bar = ColorRect.new()
	_top_bar.set_anchors_preset(Control.PRESET_TOP_WIDE)
	_top_bar.offset_top = -BAR_HEIGHT
	_top_bar.offset_bottom = 0.0
	_top_bar.color = Color(0.015, 0.025, 0.032, 0.96)
	_top_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_top_bar)

	var top_trim: ColorRect = ColorRect.new()
	top_trim.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	top_trim.offset_top = -2.0
	top_trim.color = Color(GothicStyle.ICE_CYAN.r, GothicStyle.ICE_CYAN.g, GothicStyle.ICE_CYAN.b, 0.72)
	_top_bar.add_child(top_trim)

	# Bottom Letterbox bar
	_bot_bar = ColorRect.new()
	_bot_bar.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_bot_bar.offset_top = 0.0
	_bot_bar.offset_bottom = BAR_HEIGHT
	_bot_bar.color = Color(0.015, 0.025, 0.032, 0.96)
	_bot_bar.mouse_filter = Control.MOUSE_FILTER_STOP
	_root.add_child(_bot_bar)

	var bot_trim: ColorRect = ColorRect.new()
	bot_trim.set_anchors_preset(Control.PRESET_TOP_WIDE)
	bot_trim.offset_bottom = 2.0
	bot_trim.color = Color(GothicStyle.ICE_CYAN.r, GothicStyle.ICE_CYAN.g, GothicStyle.ICE_CYAN.b, 0.72)
	_bot_bar.add_child(bot_trim)

	# Title card tucked just below top letterbox
	_title_wrap = CenterContainer.new()
	_title_wrap.set_anchors_preset(Control.PRESET_TOP_WIDE)
	_title_wrap.offset_top = BAR_HEIGHT + 16.0
	_title_wrap.offset_bottom = BAR_HEIGHT + 86.0
	_title_wrap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_title_wrap)

	_title_panel = PanelContainer.new()
	_title_panel.visible = false
	_title_panel.modulate.a = 0.0
	var tsb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, GothicStyle.GOLD_BRIGHT, 0.88, 10, 2)
	tsb.content_margin_left = 28
	tsb.content_margin_right = 28
	tsb.content_margin_top = 8
	tsb.content_margin_bottom = 8
	_title_panel.add_theme_stylebox_override("panel", tsb)
	_title_wrap.add_child(_title_panel)

	var tv: VBoxContainer = VBoxContainer.new()
	tv.alignment = BoxContainer.ALIGNMENT_CENTER
	tv.add_theme_constant_override("separation", 1)
	_title_panel.add_child(tv)

	_title_lbl = Label.new()
	_title_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_title_lbl.add_theme_font_override("font", GothicStyle.get_header_font())
	_title_lbl.add_theme_font_size_override("font_size", 20)
	_title_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	tv.add_child(_title_lbl)

	_sub_lbl = Label.new()
	_sub_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_sub_lbl.add_theme_font_size_override("font_size", 10)
	_sub_lbl.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
	tv.add_child(_sub_lbl)

	# Bottom dialogue row inside lower letterbox
	var margin: MarginContainer = MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 24)
	margin.add_theme_constant_override("margin_right", 22)
	margin.add_theme_constant_override("margin_top", 12)
	margin.add_theme_constant_override("margin_bottom", 10)
	_bot_bar.add_child(margin)

	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 14)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	margin.add_child(row)

	_portrait_frame = PanelContainer.new()
	_portrait_frame.custom_minimum_size = Vector2(70, 70)
	var pfsb: StyleBoxFlat = StyleBoxFlat.new()
	pfsb.bg_color = Color(0.04, 0.08, 0.11, 0.98)
	pfsb.border_color = GothicStyle.ICE_CYAN_BRIGHT
	pfsb.set_border_width_all(2)
	pfsb.set_corner_radius_all(3)
	pfsb.content_margin_left = 2
	pfsb.content_margin_right = 2
	pfsb.content_margin_top = 2
	pfsb.content_margin_bottom = 2
	_portrait_frame.add_theme_stylebox_override("panel", pfsb)
	row.add_child(_portrait_frame)

	_portrait_rect = TextureRect.new()
	_portrait_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_portrait_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_portrait_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	_portrait_frame.add_child(_portrait_rect)

	var text_col: VBoxContainer = VBoxContainer.new()
	text_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	text_col.alignment = BoxContainer.ALIGNMENT_CENTER
	text_col.add_theme_constant_override("separation", 2)
	row.add_child(text_col)

	var hdr: HBoxContainer = HBoxContainer.new()
	hdr.add_theme_constant_override("separation", 10)
	text_col.add_child(hdr)

	_speaker_lbl = Label.new()
	_speaker_lbl.add_theme_font_override("font", GothicStyle.get_header_font())
	_speaker_lbl.add_theme_font_size_override("font_size", 14)
	_speaker_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	hdr.add_child(_speaker_lbl)

	_role_lbl = Label.new()
	_role_lbl.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	_role_lbl.add_theme_font_size_override("font_size", 10)
	_role_lbl.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
	hdr.add_child(_role_lbl)

	_dialogue_lbl = Label.new()
	_dialogue_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_dialogue_lbl.add_theme_font_override("font", GothicStyle.get_ui_font())
	_dialogue_lbl.add_theme_font_size_override("font_size", 13)
	_dialogue_lbl.add_theme_color_override("font_color", Color(0.94, 0.97, 0.99))
	text_col.add_child(_dialogue_lbl)

	_skip_btn = Button.new()
	_skip_btn.text = "SKIP [SPACE]"
	_skip_btn.custom_minimum_size = Vector2(118, 34)
	_skip_btn.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_skip_btn.add_theme_stylebox_override("normal", GothicStyle.make_chamfer_panel_style(Color(0.05, 0.22, 0.34), GothicStyle.ICE_CYAN_BRIGHT, 0.92, 6, 1))
	_skip_btn.add_theme_stylebox_override("hover", GothicStyle.make_chamfer_panel_style(Color(0.10, 0.36, 0.50), GothicStyle.GOLD_BRIGHT, 0.98, 6, 2))
	_skip_btn.add_theme_stylebox_override("pressed", GothicStyle.make_chamfer_panel_style(Color(0.04, 0.16, 0.24), GothicStyle.ICE_CYAN, 0.98, 6, 2))
	_skip_btn.add_theme_font_override("font", GothicStyle.get_header_font())
	_skip_btn.add_theme_font_size_override("font_size", 10)
	_skip_btn.add_theme_color_override("font_color", Color(0.92, 0.99, 1.0))
	_skip_btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	_skip_btn.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		skip_requested.emit()
	)
	row.add_child(_skip_btn)


func _input(event: InputEvent) -> void:
	if not _active:
		return
	if event is InputEventKey and (event as InputEventKey).pressed and not (event as InputEventKey).echo:
		var kc: Key = (event as InputEventKey).keycode
		if kc == KEY_SPACE or kc == KEY_ESCAPE or kc == KEY_ENTER or kc == KEY_KP_ENTER:
			get_viewport().set_input_as_handled()
			skip_requested.emit()


func open_bars() -> void:
	_active = true
	visible = true
	if _bar_tween != null and _bar_tween.is_valid():
		_bar_tween.kill()
	_top_bar.offset_top = -BAR_HEIGHT
	_top_bar.offset_bottom = 0.0
	_bot_bar.offset_top = 0.0
	_bot_bar.offset_bottom = BAR_HEIGHT
	_bar_tween = create_tween()
	_bar_tween.set_parallel(true)
	_bar_tween.tween_property(_top_bar, "offset_top", 0.0, 0.26).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	_bar_tween.tween_property(_top_bar, "offset_bottom", BAR_HEIGHT, 0.26).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	_bar_tween.tween_property(_bot_bar, "offset_top", -BAR_HEIGHT, 0.26).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	_bar_tween.tween_property(_bot_bar, "offset_bottom", 0.0, 0.26).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)


func close_bars(instant: bool = false) -> void:
	_active = false
	if _type_tween != null and _type_tween.is_valid():
		_type_tween.kill()
	if _bar_tween != null and _bar_tween.is_valid():
		_bar_tween.kill()
	if _title_panel != null:
		_title_panel.visible = false
		_title_panel.modulate.a = 0.0
	if instant:
		visible = false
		return
	_bar_tween = create_tween()
	_bar_tween.set_parallel(true)
	_bar_tween.tween_property(_top_bar, "offset_top", -BAR_HEIGHT, 0.22)
	_bar_tween.tween_property(_top_bar, "offset_bottom", 0.0, 0.22)
	_bar_tween.tween_property(_bot_bar, "offset_top", 0.0, 0.22)
	_bar_tween.tween_property(_bot_bar, "offset_bottom", BAR_HEIGHT, 0.22)
	_bar_tween.chain().tween_callback(func() -> void: visible = false)


func show_title_card(title: String, subtitle: String, hold_sec: float = 2.6) -> void:
	if _title_panel == null:
		return
	_title_lbl.text = title.to_upper()
	_sub_lbl.text = subtitle.to_upper()
	_title_panel.visible = true
	_title_panel.modulate.a = 0.0
	var tw: Tween = create_tween()
	tw.tween_property(_title_panel, "modulate:a", 1.0, 0.30)
	tw.tween_interval(hold_sec)
	tw.tween_property(_title_panel, "modulate:a", 0.0, 0.45)
	tw.tween_callback(func() -> void:
		if _title_panel != null:
			_title_panel.visible = false
	)


func show_shot(speaker: String, role: String, text: String, portrait_path: String, accent_col: Color, type_duration: float = 1.2) -> void:
	_speaker_lbl.text = speaker.to_upper()
	_speaker_lbl.add_theme_color_override("font_color", accent_col.lightened(0.22))
	_role_lbl.text = role.to_upper()
	var pfsb: StyleBoxFlat = _portrait_frame.get_theme_stylebox("panel") as StyleBoxFlat
	if pfsb != null:
		pfsb.border_color = accent_col
	_portrait_rect.texture = GothicStyle.load_texture_safe(portrait_path)

	_dialogue_lbl.text = text
	_dialogue_lbl.visible_ratio = 0.0
	if _type_tween != null and _type_tween.is_valid():
		_type_tween.kill()
	_type_tween = create_tween()
	_type_tween.tween_property(_dialogue_lbl, "visible_ratio", 1.0, clampf(type_duration, 0.35, 2.2))
