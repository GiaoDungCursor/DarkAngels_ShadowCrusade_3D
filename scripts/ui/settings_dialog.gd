class_name SettingsDialog
extends CanvasLayer

signal closed

var _backdrop: ColorRect
var _diff_buttons: Dictionary = {}
var _master_slider: HSlider
var _bgm_slider: HSlider
var _sfx_slider: HSlider
var _master_val: Label
var _bgm_val: Label
var _sfx_val: Label
var _mute_check: CheckBox
var _grid_check: CheckBox
var _threat_check: CheckBox
var _intents_check: CheckBox
var _shake_check: CheckBox
var _cutscene_check: CheckBox
var _tutorial_check: CheckBox
var _diff_desc_lbl: Label
var _suppress_signals: bool = false


func _init() -> void:
	layer = 50
	visible = false


func _ready() -> void:
	_build_ui()
	_sync_from_campaign()


func open() -> void:
	_sync_from_campaign()
	visible = true


func close() -> void:
	GothicStyle.play_click_safe(self)
	visible = false
	closed.emit()


func _build_ui() -> void:
	_backdrop = ColorRect.new()
	_backdrop.set_anchors_preset(Control.PRESET_FULL_RECT)
	_backdrop.color = Color(0.01, 0.02, 0.03, 0.74)
	add_child(_backdrop)

	var center: CenterContainer = CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(center)

	var panel: PanelContainer = PanelContainer.new()
	panel.custom_minimum_size = Vector2(540, 0)
	panel.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, GothicStyle.ICE_CYAN, 0.96, 12, 2))
	center.add_child(panel)

	var root: VBoxContainer = VBoxContainer.new()
	root.add_theme_constant_override("separation", 12)
	panel.add_child(root)

	# Header
	var header: HBoxContainer = HBoxContainer.new()
	root.add_child(header)
	var title: Label = GothicStyle.make_section_title("COMMAND SETTINGS", 20, GothicStyle.ICE_CYAN_BRIGHT)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(title)
	var close_btn: Button = Button.new()
	close_btn.text = "CLOSE"
	close_btn.custom_minimum_size = Vector2(90, 32)
	GothicStyle.apply_chamfer_button_theme(close_btn, false, true, 10)
	close_btn.pressed.connect(close)
	header.add_child(close_btn)

	root.add_child(GothicStyle.make_divider(GothicStyle.ICE_CYAN, 1))

	# Difficulty section
	root.add_child(GothicStyle.make_section_title("CRUSADE DIFFICULTY", 12, GothicStyle.GOLD))
	var diff_row: HBoxContainer = HBoxContainer.new()
	diff_row.add_theme_constant_override("separation", 8)
	root.add_child(diff_row)

	var diff_defs: Array[Dictionary] = [
		{"id": "scout", "label": "SCOUT"},
		{"id": "veteran", "label": "VETERAN"},
		{"id": "deathwing", "label": "DEATHWING"}
	]
	for dd: Dictionary in diff_defs:
		var did: String = str(dd["id"])
		var btn: Button = Button.new()
		btn.text = str(dd["label"])
		btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		btn.custom_minimum_size = Vector2(0, 36)
		GothicStyle.apply_button_theme(btn, false, false, 13)
		btn.pressed.connect(_on_difficulty_selected.bind(did))
		diff_row.add_child(btn)
		_diff_buttons[did] = btn

	_diff_desc_lbl = Label.new()
	_diff_desc_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_diff_desc_lbl.add_theme_font_size_override("font_size", 11)
	_diff_desc_lbl.add_theme_color_override("font_color", GothicStyle.MUTED)
	root.add_child(_diff_desc_lbl)

	root.add_child(GothicStyle.make_divider(GothicStyle.GOLD_DARK, 1))

	# Audio section
	root.add_child(GothicStyle.make_section_title("VOX & AUDIO CHANNELS", 12, GothicStyle.GOLD))
	var m_pack: Dictionary = _make_slider_row("Master Volume", 0.85, "master_volume")
	root.add_child(m_pack["row"] as Control)
	_master_slider = m_pack["slider"] as HSlider
	_master_val = m_pack["val"] as Label

	var b_pack: Dictionary = _make_slider_row("Ambient & Music", 0.65, "bgm_volume")
	root.add_child(b_pack["row"] as Control)
	_bgm_slider = b_pack["slider"] as HSlider
	_bgm_val = b_pack["val"] as Label

	var s_pack: Dictionary = _make_slider_row("Combat SFX", 0.90, "sfx_volume")
	root.add_child(s_pack["row"] as Control)
	_sfx_slider = s_pack["slider"] as HSlider
	_sfx_val = s_pack["val"] as Label

	_mute_check = _make_toggle("Mute All Audio", "muted")
	root.add_child(_mute_check)

	root.add_child(GothicStyle.make_divider(GothicStyle.GOLD_DARK, 1))

	# Tactical overlay toggles
	root.add_child(GothicStyle.make_section_title("TACTICAL COGITATOR OVERLAYS", 12, GothicStyle.GOLD))
	var grid: GridContainer = GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 20)
	grid.add_theme_constant_override("v_separation", 8)
	root.add_child(grid)

	_grid_check = _make_toggle("Tactical Grid Lines", "show_grid")
	_threat_check = _make_toggle("Threat Overlay", "show_threat")
	_intents_check = _make_toggle("Enemy Intents", "show_intents")
	_shake_check = _make_toggle("Camera Shake", "camera_shake")
	_cutscene_check = _make_toggle("Auto-Play Cutscenes", "auto_cutscenes")
	_tutorial_check = _make_toggle("Interactive Tutorial", "show_tutorial")
	grid.add_child(_grid_check)
	grid.add_child(_threat_check)
	grid.add_child(_intents_check)
	grid.add_child(_shake_check)
	grid.add_child(_cutscene_check)
	grid.add_child(_tutorial_check)

	root.add_child(GothicStyle.make_divider(GothicStyle.ICE_CYAN, 1))

	# Footer
	var footer: HBoxContainer = HBoxContainer.new()
	footer.alignment = BoxContainer.ALIGNMENT_END
	root.add_child(footer)
	var done_btn: Button = Button.new()
	done_btn.text = "CONFIRM & CLOSE"
	done_btn.custom_minimum_size = Vector2(180, 38)
	GothicStyle.apply_chamfer_button_theme(done_btn, true, false, 12)
	done_btn.pressed.connect(close)
	footer.add_child(done_btn)


func _make_slider_row(label_text: String, default_val: float, setting_key: String) -> Dictionary:
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)

	var lbl: Label = Label.new()
	lbl.text = label_text
	lbl.custom_minimum_size = Vector2(150, 0)
	lbl.add_theme_font_size_override("font_size", 13)
	lbl.add_theme_color_override("font_color", GothicStyle.IVORY)
	row.add_child(lbl)

	var slider: HSlider = HSlider.new()
	slider.min_value = 0.0
	slider.max_value = 1.0
	slider.step = 0.05
	slider.value = default_val
	slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(slider)

	var val_lbl: Label = Label.new()
	val_lbl.text = "%d%%" % int(round(default_val * 100.0))
	val_lbl.custom_minimum_size = Vector2(48, 0)
	val_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	val_lbl.add_theme_font_size_override("font_size", 12)
	val_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	row.add_child(val_lbl)

	slider.value_changed.connect(func(v: float) -> void:
		val_lbl.text = "%d%%" % int(round(v * 100.0))
		if not _suppress_signals:
			_update_setting(setting_key, v)
	)
	return {"row": row, "slider": slider, "val": val_lbl}


func _make_toggle(label_text: String, setting_key: String) -> CheckBox:
	var cb: CheckBox = CheckBox.new()
	cb.text = label_text
	cb.add_theme_font_size_override("font_size", 13)
	cb.add_theme_color_override("font_color", GothicStyle.IVORY)
	cb.add_theme_color_override("font_hover_color", GothicStyle.GOLD_BRIGHT)
	cb.add_theme_color_override("font_pressed_color", GothicStyle.ICE_CYAN_BRIGHT)
	var cbsb: StyleBoxFlat = StyleBoxFlat.new()
	cbsb.bg_color = Color(0.04, 0.10, 0.14, 0.85)
	cbsb.border_color = Color(GothicStyle.ICE_CYAN.r, GothicStyle.ICE_CYAN.g, GothicStyle.ICE_CYAN.b, 0.65)
	cbsb.set_border_width_all(1)
	cbsb.set_corner_radius_all(3)
	cbsb.content_margin_left = 8
	cbsb.content_margin_right = 8
	cbsb.content_margin_top = 4
	cbsb.content_margin_bottom = 4
	cb.add_theme_stylebox_override("normal", cbsb)
	cb.add_theme_stylebox_override("hover", cbsb)
	cb.add_theme_stylebox_override("pressed", cbsb)
	cb.toggled.connect(func(pressed: bool) -> void:
		if not _suppress_signals:
			GothicStyle.play_click_safe(self)
			_update_setting(setting_key, pressed)
	)
	return cb


func _get_cm() -> Node:
	if is_inside_tree() and has_node("/root/CampaignManager"):
		return get_node("/root/CampaignManager")
	return null


func _get_gd() -> Node:
	if is_inside_tree() and has_node("/root/GameData"):
		return get_node("/root/GameData")
	return null


func _update_setting(key: String, value: Variant) -> void:
	var cm: Node = _get_cm()
	if cm != null and cm.has_method("update_setting"):
		cm.call("update_setting", key, value)


func _on_difficulty_selected(diff_id: String) -> void:
	GothicStyle.play_click_safe(self)
	_update_setting("difficulty", diff_id)
	_refresh_diff_buttons(diff_id)


func _refresh_diff_buttons(active_diff: String) -> void:
	for did_var: Variant in _diff_buttons.keys():
		var did: String = str(did_var)
		var btn: Button = _diff_buttons[did] as Button
		GothicStyle.apply_chamfer_button_theme(btn, did == active_diff, did == "deathwing" and did == active_diff, 12)
	var gd: Node = _get_gd()
	if gd != null and gd.has_method("get_difficulty_mult"):
		var info: Dictionary = gd.call("get_difficulty_mult", active_diff)
		_diff_desc_lbl.text = str(info.get("desc", ""))


func _sync_from_campaign() -> void:
	var cm: Node = _get_cm()
	if cm == null:
		return
	var s: Dictionary = cm.get("settings") as Dictionary if cm.get("settings") is Dictionary else {}
	_suppress_signals = true
	var diff_id: String = str(s.get("difficulty", "veteran"))
	_refresh_diff_buttons(diff_id)

	var mv: float = float(s.get("master_volume", 0.85))
	var bv: float = float(s.get("bgm_volume", 0.65))
	var sv: float = float(s.get("sfx_volume", 0.90))
	_master_slider.value = mv
	_master_val.text = "%d%%" % int(round(mv * 100.0))
	_bgm_slider.value = bv
	_bgm_val.text = "%d%%" % int(round(bv * 100.0))
	_sfx_slider.value = sv
	_sfx_val.text = "%d%%" % int(round(sv * 100.0))

	_mute_check.button_pressed = bool(s.get("muted", false))
	_grid_check.button_pressed = bool(s.get("show_grid", true))
	_threat_check.button_pressed = bool(s.get("show_threat", true))
	_intents_check.button_pressed = bool(s.get("show_intents", true))
	_shake_check.button_pressed = bool(s.get("camera_shake", true))
	if _cutscene_check != null:
		_cutscene_check.button_pressed = bool(s.get("auto_cutscenes", true))
	if _tutorial_check != null:
		_tutorial_check.button_pressed = bool(s.get("show_tutorial", true))
	_suppress_signals = false


func _unhandled_input(event: InputEvent) -> void:
	if visible and event is InputEventKey and (event as InputEventKey).pressed and (event as InputEventKey).keycode == KEY_ESCAPE:
		get_viewport().set_input_as_handled()
		close()
