class_name BattleHud
extends CanvasLayer

var _engine: BattleEngine = null
var _camera_rig: Node = null

var _op_label: Label
var _diff_btn: Button
var _phase_pill: PanelContainer
var _phase_lbl: Label
var _cp_lbl: Label
var _obj_hbox: HBoxContainer

var _squad_vbox: VBoxContainer
var _reserve_toggle_btn: Button
var _reserve_drawer: VBoxContainer
var _reserve_expanded: bool = true

var _intel_toggle_btn: Button
var _intel_panel: PanelContainer
var _intel_expanded: bool = true
var _intel_vbox: VBoxContainer
var _log_vbox: VBoxContainer
var _log_scroll: ScrollContainer

var _dock_portrait: TextureRect
var _dock_name_lbl: Label
var _dock_stats_lbl: Label
var _dock_ap_hbox: HBoxContainer
var _dock_actions_hbox: HBoxContainer
var _end_turn_btn: Button

var _banner_panel: PanelContainer
var _banner_lbl: Label
var _banner_tween: Tween = null

var _toast_panel: PanelContainer = null
var _toast_lbl: Label = null
var _toast_tween: Tween = null

var _end_turn_highlight: bool = false
var _end_turn_default_style: StyleBoxFlat = null
var _end_turn_pulse_style: StyleBoxFlat = null
var _pulse_time: float = 0.0
var _onboarding_shown: bool = false

var _pause_layer: CanvasLayer
var _help_layer: CanvasLayer
var _settings_dlg: SettingsDialog
var _codex_dlg: CodexPanel
var _result_overlay: ResultOverlay
var _hud_root: Control


func _init() -> void:
	layer = 20


func _ready() -> void:
	_build_hud()
	_build_overlays()


func _process(delta: float) -> void:
	if _end_turn_highlight and _end_turn_btn != null and _end_turn_pulse_style != null and not _end_turn_btn.disabled:
		_pulse_time += delta
		var w: float = 0.5 + 0.5 * sin(_pulse_time * 5.8)
		_end_turn_pulse_style.border_color = Color(0.88, 0.64, 0.14).lerp(Color(1.0, 0.94, 0.42), w)
		_end_turn_pulse_style.bg_color = Color(0.14, 0.22, 0.09, 0.94).lerp(Color(0.28, 0.30, 0.08, 0.98), w * 0.7)
		_end_turn_btn.add_theme_color_override("font_color", Color(1.0, 0.90, 0.45).lerp(Color(1.0, 0.98, 0.80), w))


func setup(engine: BattleEngine, camera_rig: Node) -> void:
	_engine = engine
	_camera_rig = camera_rig
	if _engine != null:
		if not _engine.state_changed.is_connected(update_all):
			_engine.state_changed.connect(update_all)
		if not _engine.log_added.is_connected(_on_log_added):
			_engine.log_added.connect(_on_log_added)
		if not _engine.phase_changed.is_connected(_on_phase_changed):
			_engine.phase_changed.connect(_on_phase_changed)
		if not _engine.mission_ended.is_connected(show_mission_result):
			_engine.mission_ended.connect(show_mission_result)
		if not _engine.vfx_triggered.is_connected(_on_vfx_toast_check):
			_engine.vfx_triggered.connect(_on_vfx_toast_check)
		if _engine.has_signal("pod_activated") and not _engine.pod_activated.is_connected(_on_pod_activated):
			_engine.pod_activated.connect(_on_pod_activated)
	_rebuild_log_full()
	update_all()

	var qa_mode: bool = "--qa-capture" in OS.get_cmdline_user_args()
	if not qa_mode and not _onboarding_shown and _engine != null and _engine.turn_number == 1 and _engine.phase == "squad":
		_onboarding_shown = true
		show_action_toast("3 AP • 100% HIT! Break STUN bars to EXECUTE (+1 Squad AP) • [K] Force Strike • [T] Aegis Shield", false, 5.2)


func _build_hud() -> void:
	_hud_root = Control.new()
	_hud_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_hud_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_hud_root)

	_build_top_bar()
	_build_left_squad_rail()
	_build_right_auspex_panel()
	_build_bottom_dock()
	_build_phase_banner()
	_build_action_toast()


func _build_top_bar() -> void:
	var bar_bg: PanelContainer = PanelContainer.new()
	bar_bg.set_anchors_preset(Control.PRESET_TOP_WIDE)
	bar_bg.custom_minimum_size = Vector2(0, 48)
	bar_bg.offset_left = 12
	bar_bg.offset_right = -12
	bar_bg.offset_top = 8
	bar_bg.offset_bottom = 56
	var sb: StyleBoxFlat = GothicStyle.make_panel_style(0.84, GothicStyle.GOLD_DARK, 1, 5, Color(0.03, 0.05, 0.05))
	sb.content_margin_left = 12
	sb.content_margin_right = 10
	sb.content_margin_top = 4
	sb.content_margin_bottom = 4
	bar_bg.add_theme_stylebox_override("panel", sb)
	_hud_root.add_child(bar_bg)

	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	bar_bg.add_child(row)

	# Operation Name
	_op_label = Label.new()
	_op_label.text = "I. ASHEN LANDING"
	_op_label.add_theme_font_override("font", GothicStyle.get_header_font())
	_op_label.add_theme_font_size_override("font_size", 14)
	_op_label.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	row.add_child(_op_label)

	# Clickable Difficulty Pill
	_diff_btn = Button.new()
	_diff_btn.text = "SCOUT (EASY)"
	_diff_btn.tooltip_text = "Click to adjust crusade difficulty"
	_diff_btn.custom_minimum_size = Vector2(96, 24)
	GothicStyle.apply_button_theme(_diff_btn, false, false, 10)
	var dbs: StyleBoxFlat = _diff_btn.get_theme_stylebox("normal").duplicate() as StyleBoxFlat
	dbs.content_margin_left = 8
	dbs.content_margin_right = 8
	dbs.content_margin_top = 2
	dbs.content_margin_bottom = 2
	_diff_btn.add_theme_stylebox_override("normal", dbs)
	_diff_btn.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		_settings_dlg.open()
	)
	row.add_child(_diff_btn)

	# Phase Pill
	_phase_pill = PanelContainer.new()
	var psb: StyleBoxFlat = GothicStyle.make_panel_style(0.90, GothicStyle.EMERALD_BRIGHT, 1, 3, Color(0.06, 0.18, 0.11))
	psb.content_margin_left = 9
	psb.content_margin_right = 9
	psb.content_margin_top = 3
	psb.content_margin_bottom = 3
	_phase_pill.add_theme_stylebox_override("panel", psb)
	row.add_child(_phase_pill)
	_phase_lbl = Label.new()
	_phase_lbl.text = "TURN 1 • SQUAD"
	_phase_lbl.add_theme_font_size_override("font_size", 11)
	_phase_lbl.add_theme_color_override("font_color", Color(0.55, 0.98, 0.68))
	_phase_pill.add_child(_phase_lbl)

	# CP Crystals
	var cp_pill: PanelContainer = PanelContainer.new()
	var cpsb: StyleBoxFlat = GothicStyle.make_panel_style(0.90, GothicStyle.CYAN, 1, 3, Color(0.04, 0.11, 0.16))
	cpsb.content_margin_left = 9
	cpsb.content_margin_right = 9
	cpsb.content_margin_top = 3
	cpsb.content_margin_bottom = 3
	cp_pill.add_theme_stylebox_override("panel", cpsb)
	row.add_child(cp_pill)
	_cp_lbl = Label.new()
	_cp_lbl.text = "6/10 CP"
	_cp_lbl.add_theme_font_size_override("font_size", 12)
	_cp_lbl.add_theme_color_override("font_color", GothicStyle.CYAN)
	cp_pill.add_child(_cp_lbl)

	# Compact Objectives strip
	_obj_hbox = HBoxContainer.new()
	_obj_hbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_obj_hbox.add_theme_constant_override("separation", 6)
	_obj_hbox.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_child(_obj_hbox)

	# Camera / Help / Pause mini buttons
	var rot_l: Button = _make_mini_icon_btn("<", "Rotate Camera Left [Z]")
	rot_l.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		if _camera_rig != null and _camera_rig.has_method("orbit"):
			_camera_rig.call("orbit", -0.55, 0.0)
	)
	row.add_child(rot_l)

	var rot_r: Button = _make_mini_icon_btn(">", "Rotate Camera Right [X]")
	rot_r.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		if _camera_rig != null and _camera_rig.has_method("orbit"):
			_camera_rig.call("orbit", 0.55, 0.0)
	)
	row.add_child(rot_r)

	var center_b: Button = _make_mini_icon_btn("O", "Center on Selected Hero [C]")
	center_b.pressed.connect(_focus_selected_hero)
	row.add_child(center_b)

	var help_b: Button = _make_mini_icon_btn("?", "Controls & Tactics [H]")
	help_b.pressed.connect(toggle_help)
	row.add_child(help_b)

	var pause_b: Button = _make_mini_icon_btn("||", "Pause [Esc]")
	pause_b.pressed.connect(toggle_pause)
	row.add_child(pause_b)


func _make_mini_icon_btn(icon_txt: String, tip: String) -> Button:
	var btn: Button = Button.new()
	btn.text = icon_txt
	btn.tooltip_text = tip
	btn.custom_minimum_size = Vector2(32, 30)
	GothicStyle.apply_button_theme(btn, false, false, 12)
	var sb: StyleBoxFlat = btn.get_theme_stylebox("normal").duplicate() as StyleBoxFlat
	sb.content_margin_left = 4
	sb.content_margin_right = 4
	sb.content_margin_top = 2
	sb.content_margin_bottom = 2
	btn.add_theme_stylebox_override("normal", sb)
	return btn


func _build_left_squad_rail() -> void:
	var rail: VBoxContainer = VBoxContainer.new()
	rail.position = Vector2(12, 66)
	rail.custom_minimum_size = Vector2(196, 0)
	rail.add_theme_constant_override("separation", 6)
	rail.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_root.add_child(rail)

	_squad_vbox = VBoxContainer.new()
	_squad_vbox.add_theme_constant_override("separation", 5)
	_squad_vbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rail.add_child(_squad_vbox)

	# Collapsible Reserve Drop Pods drawer
	_reserve_toggle_btn = Button.new()
	_reserve_toggle_btn.text = "v RESERVE PODS (2 CP)"
	_reserve_toggle_btn.custom_minimum_size = Vector2(196, 28)
	GothicStyle.apply_button_theme(_reserve_toggle_btn, false, false, 10)
	_reserve_toggle_btn.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		_reserve_expanded = not _reserve_expanded
		_refresh_reserve_drawer()
	)
	rail.add_child(_reserve_toggle_btn)

	_reserve_drawer = VBoxContainer.new()
	_reserve_drawer.add_theme_constant_override("separation", 4)
	_reserve_drawer.visible = true
	rail.add_child(_reserve_drawer)


func _build_right_auspex_panel() -> void:
	var holder: VBoxContainer = VBoxContainer.new()
	holder.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	holder.offset_left = -248
	holder.offset_right = -12
	holder.offset_top = 66
	holder.offset_bottom = 450
	holder.add_theme_constant_override("separation", 6)
	holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_root.add_child(holder)

	_intel_toggle_btn = Button.new()
	_intel_toggle_btn.text = "AUSPEX INTEL  v"
	_intel_toggle_btn.custom_minimum_size = Vector2(236, 26)
	GothicStyle.apply_button_theme(_intel_toggle_btn, false, false, 10)
	_intel_toggle_btn.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		_intel_expanded = not _intel_expanded
		_intel_panel.visible = _intel_expanded
		_intel_toggle_btn.text = "AUSPEX INTEL  v" if _intel_expanded else "AUSPEX INTEL  >"
	)
	holder.add_child(_intel_toggle_btn)

	_intel_panel = PanelContainer.new()
	_intel_panel.custom_minimum_size = Vector2(236, 0)
	var sb: StyleBoxFlat = GothicStyle.make_panel_style(0.82, GothicStyle.GOLD_DARK, 1, 5, Color(0.03, 0.05, 0.05))
	sb.content_margin_left = 9
	sb.content_margin_right = 9
	sb.content_margin_top = 7
	sb.content_margin_bottom = 7
	_intel_panel.add_theme_stylebox_override("panel", sb)
	holder.add_child(_intel_panel)

	var inner: VBoxContainer = VBoxContainer.new()
	inner.add_theme_constant_override("separation", 6)
	_intel_panel.add_child(inner)

	_intel_vbox = VBoxContainer.new()
	_intel_vbox.add_theme_constant_override("separation", 4)
	inner.add_child(_intel_vbox)

	inner.add_child(GothicStyle.make_divider(GothicStyle.GOLD_DARK, 1))
	inner.add_child(GothicStyle.make_section_title("VOX LOG", 9, GothicStyle.GOLD))

	_log_scroll = ScrollContainer.new()
	_log_scroll.custom_minimum_size = Vector2(0, 128)
	_log_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	inner.add_child(_log_scroll)

	_log_vbox = VBoxContainer.new()
	_log_vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_log_vbox.add_theme_constant_override("separation", 2)
	_log_scroll.add_child(_log_vbox)


func _build_bottom_dock() -> void:
	var anchor: Control = Control.new()
	anchor.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	anchor.offset_top = -94
	anchor.offset_bottom = -12
	anchor.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_root.add_child(anchor)

	var center: CenterContainer = CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	anchor.add_child(center)

	var dock: PanelContainer = PanelContainer.new()
	var dsb: StyleBoxFlat = GothicStyle.make_panel_style(0.88, GothicStyle.GOLD, 1, 6, Color(0.03, 0.05, 0.05))
	dsb.content_margin_left = 10
	dsb.content_margin_right = 10
	dsb.content_margin_top = 7
	dsb.content_margin_bottom = 7
	dock.add_theme_stylebox_override("panel", dsb)
	center.add_child(dock)

	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	dock.add_child(row)

	# Selected Hero portrait + compact telemetry
	var hero_card: HBoxContainer = HBoxContainer.new()
	hero_card.add_theme_constant_override("separation", 8)
	row.add_child(hero_card)

	var p_frame: PanelContainer = PanelContainer.new()
	var pfsb: StyleBoxFlat = GothicStyle.make_panel_style(0.95, GothicStyle.GOLD_DARK, 1, 3, Color(0.04, 0.05, 0.06))
	pfsb.content_margin_left = 1
	pfsb.content_margin_right = 1
	pfsb.content_margin_top = 1
	pfsb.content_margin_bottom = 1
	p_frame.add_theme_stylebox_override("panel", pfsb)
	hero_card.add_child(p_frame)
	_dock_portrait = TextureRect.new()
	_dock_portrait.custom_minimum_size = Vector2(54, 58)
	_dock_portrait.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_dock_portrait.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	p_frame.add_child(_dock_portrait)

	var hv: VBoxContainer = VBoxContainer.new()
	hv.custom_minimum_size = Vector2(118, 0)
	hv.alignment = BoxContainer.ALIGNMENT_CENTER
	hv.add_theme_constant_override("separation", 2)
	hero_card.add_child(hv)
	_dock_name_lbl = Label.new()
	_dock_name_lbl.text = "Azrael Varro"
	_dock_name_lbl.clip_text = true
	_dock_name_lbl.add_theme_font_size_override("font_size", 12)
	_dock_name_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	hv.add_child(_dock_name_lbl)
	_dock_stats_lbl = Label.new()
	_dock_stats_lbl.text = "HP 130/130 • ARM 6"
	_dock_stats_lbl.add_theme_font_size_override("font_size", 10)
	_dock_stats_lbl.add_theme_color_override("font_color", Color(0.48, 0.94, 0.64))
	hv.add_child(_dock_stats_lbl)
	_dock_ap_hbox = HBoxContainer.new()
	_dock_ap_hbox.add_theme_constant_override("separation", 4)
	hv.add_child(_dock_ap_hbox)

	var vsep: ColorRect = ColorRect.new()
	vsep.color = Color(GothicStyle.GOLD_DARK.r, GothicStyle.GOLD_DARK.g, GothicStyle.GOLD_DARK.b, 0.55)
	vsep.custom_minimum_size = Vector2(1, 52)
	row.add_child(vsep)

	# Action / Skill Buttons
	_dock_actions_hbox = HBoxContainer.new()
	_dock_actions_hbox.add_theme_constant_override("separation", 4)
	row.add_child(_dock_actions_hbox)

	var vsep2: ColorRect = ColorRect.new()
	vsep2.color = Color(GothicStyle.GOLD_DARK.r, GothicStyle.GOLD_DARK.g, GothicStyle.GOLD_DARK.b, 0.55)
	vsep2.custom_minimum_size = Vector2(1, 52)
	row.add_child(vsep2)

	# End Turn CTA
	_end_turn_btn = Button.new()
	_end_turn_btn.text = "END TURN\n[SPACE]"
	_end_turn_btn.tooltip_text = "End Squad Turn [SPACE]"
	_end_turn_btn.custom_minimum_size = Vector2(104, 56)
	GothicStyle.apply_button_theme(_end_turn_btn, true, false, 11)
	_end_turn_default_style = GothicStyle.make_button_style("normal", true, false, 4)
	_end_turn_default_style.border_color = GothicStyle.GOLD_BRIGHT
	_end_turn_default_style.set_border_width_all(2)
	_end_turn_pulse_style = GothicStyle.make_button_style("normal", true, false, 4)
	_end_turn_pulse_style.border_color = Color(1.0, 0.92, 0.36)
	_end_turn_pulse_style.bg_color = Color(0.22, 0.28, 0.09, 0.96)
	_end_turn_pulse_style.set_border_width_all(3)
	_end_turn_btn.add_theme_stylebox_override("normal", _end_turn_default_style)
	_end_turn_btn.pressed.connect(_on_end_turn_pressed)
	row.add_child(_end_turn_btn)


func _build_phase_banner() -> void:
	var wrap: CenterContainer = CenterContainer.new()
	wrap.set_anchors_preset(Control.PRESET_TOP_WIDE)
	wrap.offset_top = 86
	wrap.offset_bottom = 148
	wrap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_root.add_child(wrap)

	_banner_panel = PanelContainer.new()
	_banner_panel.visible = false
	_banner_panel.modulate.a = 0.0
	_banner_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sb: StyleBoxFlat = GothicStyle.make_panel_style(0.92, GothicStyle.GOLD_BRIGHT, 2, 4, Color(0.06, 0.14, 0.09))
	sb.content_margin_left = 36
	sb.content_margin_right = 36
	sb.content_margin_top = 10
	sb.content_margin_bottom = 10
	_banner_panel.add_theme_stylebox_override("panel", sb)
	wrap.add_child(_banner_panel)

	_banner_lbl = Label.new()
	_banner_lbl.text = "TURN 1 — SQUAD PHASE"
	_banner_lbl.add_theme_font_size_override("font_size", 22)
	_banner_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	_banner_panel.add_child(_banner_lbl)


func _build_action_toast() -> void:
	var wrap: CenterContainer = CenterContainer.new()
	wrap.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	wrap.offset_top = -142
	wrap.offset_bottom = -102
	wrap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_root.add_child(wrap)

	_toast_panel = PanelContainer.new()
	_toast_panel.visible = false
	_toast_panel.modulate.a = 0.0
	_toast_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sb: StyleBoxFlat = GothicStyle.make_panel_style(0.88, GothicStyle.GOLD, 1, 14, Color(0.03, 0.05, 0.06))
	sb.content_margin_left = 18
	sb.content_margin_right = 18
	sb.content_margin_top = 6
	sb.content_margin_bottom = 6
	_toast_panel.add_theme_stylebox_override("panel", sb)
	wrap.add_child(_toast_panel)

	_toast_lbl = Label.new()
	_toast_lbl.text = ""
	_toast_lbl.add_theme_font_size_override("font_size", 12)
	_toast_lbl.add_theme_color_override("font_color", GothicStyle.IVORY)
	_toast_panel.add_child(_toast_lbl)


func _build_overlays() -> void:
	_settings_dlg = SettingsDialog.new()
	add_child(_settings_dlg)

	_codex_dlg = CodexPanel.new()
	add_child(_codex_dlg)

	_result_overlay = ResultOverlay.new()
	_result_overlay.next_operation_requested.connect(_on_next_operation)
	_result_overlay.retry_requested.connect(_on_retry_operation)
	_result_overlay.war_room_requested.connect(func() -> void:
		get_tree().change_scene_to_file("res://scenes/war_room.tscn")
	)
	_result_overlay.main_menu_requested.connect(func() -> void:
		get_tree().change_scene_to_file("res://scenes/main_menu.tscn")
	)
	add_child(_result_overlay)

	# Pause Menu Layer
	_pause_layer = CanvasLayer.new()
	_pause_layer.layer = 42
	_pause_layer.visible = false
	add_child(_pause_layer)
	var pbg: ColorRect = ColorRect.new()
	pbg.set_anchors_preset(Control.PRESET_FULL_RECT)
	pbg.color = Color(0.01, 0.02, 0.03, 0.72)
	_pause_layer.add_child(pbg)
	var pcc: CenterContainer = CenterContainer.new()
	pcc.set_anchors_preset(Control.PRESET_FULL_RECT)
	_pause_layer.add_child(pcc)
	var pp: PanelContainer = PanelContainer.new()
	pp.custom_minimum_size = Vector2(340, 0)
	pp.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.95, GothicStyle.GOLD, 2, 6))
	pcc.add_child(pp)
	var pv: VBoxContainer = VBoxContainer.new()
	pv.add_theme_constant_override("separation", 10)
	pp.add_child(pv)
	var pt: Label = GothicStyle.make_section_title("COMMAND PAUSED", 20, GothicStyle.GOLD_BRIGHT)
	pt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	pv.add_child(pt)
	pv.add_child(GothicStyle.make_divider(GothicStyle.GOLD_DARK, 1))
	_add_pause_btn(pv, "RESUME BATTLE", true, false, toggle_pause)
	_add_pause_btn(pv, "SETTINGS", false, false, func() -> void: _settings_dlg.open())
	_add_pause_btn(pv, "CODEX & TACTICS", false, false, func() -> void: _codex_dlg.open("tactics"))
	_add_pause_btn(pv, "RESTART OPERATION", false, false, _on_retry_operation)
	_add_pause_btn(pv, "RETURN TO WAR ROOM", false, false, func() -> void:
		get_tree().change_scene_to_file("res://scenes/war_room.tscn")
	)
	_add_pause_btn(pv, "MAIN MENU", false, true, func() -> void:
		get_tree().change_scene_to_file("res://scenes/main_menu.tscn")
	)

	# Controls Help Overlay
	_help_layer = CanvasLayer.new()
	_help_layer.layer = 41
	_help_layer.visible = false
	add_child(_help_layer)
	var hbg: ColorRect = ColorRect.new()
	hbg.set_anchors_preset(Control.PRESET_FULL_RECT)
	hbg.color = Color(0.01, 0.02, 0.03, 0.72)
	_help_layer.add_child(hbg)
	var hcc: CenterContainer = CenterContainer.new()
	hcc.set_anchors_preset(Control.PRESET_FULL_RECT)
	_help_layer.add_child(hcc)
	var hp: PanelContainer = PanelContainer.new()
	hp.custom_minimum_size = Vector2(560, 0)
	hp.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.95, GothicStyle.GOLD, 2, 6))
	hcc.add_child(hp)
	var hv: VBoxContainer = VBoxContainer.new()
	hv.add_theme_constant_override("separation", 10)
	hp.add_child(hv)
	hv.add_child(GothicStyle.make_section_title("TACTICAL CONTROLS & 3D RULES", 18, GothicStyle.GOLD_BRIGHT))
	hv.add_child(GothicStyle.make_divider(GothicStyle.GOLD_DARK, 1))
	var cg: GridContainer = GridContainer.new()
	cg.columns = 2
	cg.add_theme_constant_override("h_separation", 24)
	cg.add_theme_constant_override("v_separation", 5)
	hv.add_child(cg)
	for pair: Array in [
		["Left Click", "Move / 100% Attack / One-Click Execute"],
		["Right Drag / Z, X", "Orbit 3D Camera (full 360° miniatures!)"],
		["Middle Drag / WASD", "Pan Across Diorama"],
		["Mouse Wheel", "Zoom In / Out"],
		["1 – 4  /  Tab", "Select Hero / Cycle Ready (3 AP each!)"],
		["M  /  F  /  K", "Move/Dash / Attack / Force Strike (+12 DMG, +2 Stun)"],
		["Q  /  E  /  R", "Signature Skills 1 / 2 / 3"],
		["T  /  O  /  G", "Aegis Shield / Overwatch (+15 SHD) / Med-Stim"],
		["B  /  V  /  U", "Melta Bomb / Free Drop Beacon / Undo Move"],
		["Space  /  C  /  H  /  Esc", "End Turn / Reset Camera / Help / Pause"]
	]:
		var k: Label = Label.new()
		k.text = str(pair[0])
		k.add_theme_font_size_override("font_size", 12)
		k.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
		cg.add_child(k)
		var v: Label = Label.new()
		v.text = str(pair[1])
		v.add_theme_font_size_override("font_size", 12)
		v.add_theme_color_override("font_color", GothicStyle.IVORY)
		cg.add_child(v)
	var hg_note: PanelContainer = PanelContainer.new()
	hg_note.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.90, GothicStyle.GOLD, 1, 3, Color(0.11, 0.09, 0.03)))
	hv.add_child(hg_note)
	var hgl: Label = Label.new()
	hgl.text = "STUN & EXECUTE: Shots always hit (100%!). Break an enemy's amber Stun bar, then click them to Execute: instant kill (80 true DMG vs Boss) and +1 AP to EVERY hero!"
	hgl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	hgl.add_theme_font_size_override("font_size", 11)
	hgl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	hg_note.add_child(hgl)
	var hclose: Button = Button.new()
	hclose.text = "CLOSE [H]"
	hclose.custom_minimum_size = Vector2(0, 36)
	GothicStyle.apply_button_theme(hclose, true, false, 12)
	hclose.pressed.connect(toggle_help)
	hv.add_child(hclose)


func _add_pause_btn(parent: VBoxContainer, txt: String, primary: bool, danger: bool, cb: Callable) -> void:
	var btn: Button = Button.new()
	btn.text = txt
	btn.custom_minimum_size = Vector2(0, 38)
	GothicStyle.apply_button_theme(btn, primary, danger, 13)
	btn.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		cb.call()
	)
	parent.add_child(btn)


# ---------- Public API ----------

func update_all() -> void:
	if _engine == null or _op_label == null:
		return
	var map_data: Dictionary = _engine.map_data
	_op_label.text = str(map_data.get("title", "OPERATION")).to_upper()
	if _diff_btn != null:
		_diff_btn.text = "SCOUT (EASY)" if _engine.difficulty == "scout" else str(_engine.difficulty).to_upper()

	var is_squad_phase: bool = (_engine.phase == "squad")
	_phase_lbl.text = "TURN %d • %s" % [_engine.turn_number, "SQUAD" if is_squad_phase else "ENEMY"]
	var psb: StyleBoxFlat = GothicStyle.make_panel_style(
		0.90,
		GothicStyle.EMERALD_BRIGHT if is_squad_phase else GothicStyle.CRIMSON,
		1, 3,
		Color(0.06, 0.18, 0.11) if is_squad_phase else Color(0.22, 0.06, 0.06)
	)
	psb.content_margin_left = 9
	psb.content_margin_right = 9
	psb.content_margin_top = 3
	psb.content_margin_bottom = 3
	_phase_pill.add_theme_stylebox_override("panel", psb)
	_phase_lbl.add_theme_color_override("font_color", Color(0.55, 0.98, 0.68) if is_squad_phase else Color(1.0, 0.56, 0.50))

	_cp_lbl.text = "%d/%d CP" % [_engine.command_points, _engine.max_command_points]
	_end_turn_btn.disabled = (not is_squad_phase) or (_engine.mission_status != "active")
	var all_acted: bool = is_squad_phase and (_engine.mission_status == "active") and (not _has_any_ready_hero())
	_end_turn_highlight = all_acted
	if all_acted:
		_end_turn_btn.text = "ALL ACTED\nEND TURN"
		_end_turn_btn.tooltip_text = "ALL ACTED — END TURN [SPACE]"
		if _end_turn_pulse_style != null:
			_end_turn_btn.add_theme_stylebox_override("normal", _end_turn_pulse_style)
			_end_turn_btn.add_theme_stylebox_override("hover", _end_turn_pulse_style)
	else:
		_end_turn_btn.text = "END TURN\n[SPACE]"
		_end_turn_btn.tooltip_text = "End Squad Turn [SPACE]"
		if _end_turn_default_style != null:
			_end_turn_btn.add_theme_stylebox_override("normal", _end_turn_default_style)
		_end_turn_btn.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)

	_refresh_objectives()
	_refresh_squad_rail()
	_refresh_reserve_drawer()
	_refresh_auspex_intel()
	_refresh_bottom_dock()


func _has_any_ready_hero() -> bool:
	if _engine == null:
		return false
	if _engine.has_method("has_any_ready_hero"):
		return bool(_engine.call("has_any_ready_hero"))
	for h: Dictionary in _engine.squad:
		if bool(h.get("alive", false)) and bool(h.get("deployed", false)) and not bool(h.get("extracted", false)) and int(h.get("ap", 0)) > 0:
			return true
	return false


func show_phase_banner(text: String, is_enemy: bool = false) -> void:
	if _banner_panel == null:
		return
	_banner_lbl.text = text
	var bcol: Color = GothicStyle.CRIMSON if is_enemy else GothicStyle.GOLD_BRIGHT
	var bgcol: Color = Color(0.20, 0.04, 0.04) if is_enemy else Color(0.06, 0.15, 0.09)
	var sb: StyleBoxFlat = GothicStyle.make_panel_style(0.92, bcol, 2, 4, bgcol)
	sb.content_margin_left = 36
	sb.content_margin_right = 36
	sb.content_margin_top = 10
	sb.content_margin_bottom = 10
	_banner_panel.add_theme_stylebox_override("panel", sb)
	_banner_lbl.add_theme_color_override("font_color", Color(1.0, 0.56, 0.50) if is_enemy else GothicStyle.GOLD_BRIGHT)

	if _banner_tween != null and _banner_tween.is_valid():
		_banner_tween.kill()
	_banner_panel.visible = true
	_banner_panel.modulate.a = 0.0
	_banner_tween = create_tween()
	_banner_tween.tween_property(_banner_panel, "modulate:a", 1.0, 0.18)
	_banner_tween.tween_interval(1.05)
	_banner_tween.tween_property(_banner_panel, "modulate:a", 0.0, 0.35)
	_banner_tween.tween_callback(func() -> void: _banner_panel.visible = false)


func hide_phase_banner() -> void:
	if _banner_tween != null and _banner_tween.is_valid():
		_banner_tween.kill()
	if _banner_panel != null:
		_banner_panel.visible = false
		_banner_panel.modulate.a = 0.0
	if _toast_tween != null and _toast_tween.is_valid():
		_toast_tween.kill()
	if _toast_panel != null:
		_toast_panel.visible = false
		_toast_panel.modulate.a = 0.0


func show_action_toast(msg: String, is_warning: bool = false, duration: float = 2.4) -> void:
	if _toast_panel == null or _toast_lbl == null or msg.is_empty():
		return
	_toast_lbl.text = msg
	var bcol: Color = Color(1.0, 0.56, 0.18) if is_warning else GothicStyle.GOLD_BRIGHT
	var bgcol: Color = Color(0.18, 0.07, 0.03) if is_warning else Color(0.04, 0.09, 0.08)
	var tcol: Color = Color(1.0, 0.86, 0.62) if is_warning else GothicStyle.IVORY
	var sb: StyleBoxFlat = GothicStyle.make_panel_style(0.90, bcol, 1, 14, bgcol)
	sb.content_margin_left = 18
	sb.content_margin_right = 18
	sb.content_margin_top = 6
	sb.content_margin_bottom = 6
	_toast_panel.add_theme_stylebox_override("panel", sb)
	_toast_lbl.add_theme_color_override("font_color", tcol)

	if _toast_tween != null and _toast_tween.is_valid():
		_toast_tween.kill()
	var hold_t: float = maxf(0.4, duration - 0.45)
	_toast_panel.visible = true
	_toast_panel.modulate.a = 0.0
	_toast_tween = create_tween()
	_toast_tween.tween_property(_toast_panel, "modulate:a", 1.0, 0.15)
	_toast_tween.tween_interval(hold_t)
	_toast_tween.tween_property(_toast_panel, "modulate:a", 0.0, 0.30)
	_toast_tween.tween_callback(func() -> void: _toast_panel.visible = false)


func show_mission_result(victory: bool, summary: Dictionary) -> void:
	_result_overlay.show_result(victory, summary)


func toggle_pause() -> void:
	GothicStyle.play_click_safe(self)
	_help_layer.visible = false
	_pause_layer.visible = not _pause_layer.visible


func toggle_help() -> void:
	GothicStyle.play_click_safe(self)
	_pause_layer.visible = false
	_help_layer.visible = not _help_layer.visible


# ---------- Refresh Sections ----------

func _refresh_objectives() -> void:
	for c: Node in _obj_hbox.get_children():
		c.queue_free()
	var bases_left: int = 0
	var structures_left: int = 0
	var cipher_count: int = 0
	for obj: Dictionary in _engine.objectives:
		if bool(obj.get("completed", false)):
			continue
		var t: String = str(obj.get("type", ""))
		if t == "base":
			bases_left += 1
		elif t == "destroy_structure":
			structures_left += 1
		elif t == "cipher":
			cipher_count += 1
	if bases_left > 0 or str(_engine.map_data.get("objective_type", "")) == "destroy_bases_and_boss":
		_obj_hbox.add_child(GothicStyle.make_badge_label("BASES: %d" % bases_left, GothicStyle.AMBER if bases_left > 0 else GothicStyle.EMERALD_BRIGHT, 10))
	if structures_left > 0 or str(_engine.map_data.get("objective_type", "")).contains("beacon") or str(_engine.map_data.get("objective_type", "")).contains("relays"):
		_obj_hbox.add_child(GothicStyle.make_badge_label("NODES: %d" % structures_left, GothicStyle.VIOLET if structures_left > 0 else GothicStyle.EMERALD_BRIGHT, 10))
	if str(_engine.map_data.get("objective_type", "")) == "recover_cipher_and_extract":
		_obj_hbox.add_child(GothicStyle.make_badge_label("CIPHER: %s" % ("OK" if _engine.relic_recovered else "PENDING"), GothicStyle.EMERALD_BRIGHT if _engine.relic_recovered else GothicStyle.GOLD, 10))
		_obj_hbox.add_child(GothicStyle.make_badge_label("EXTRACT: %d/2" % _engine.extracted_heroes.size(), GothicStyle.CYAN, 10))
	if not str(_engine.map_data.get("boss_kind", "")).is_empty():
		_obj_hbox.add_child(GothicStyle.make_badge_label("BOSS: %s" % ("SLAIN" if _engine.boss_defeated else "ACTIVE"), GothicStyle.EMERALD_BRIGHT if _engine.boss_defeated else GothicStyle.CRIMSON, 10))


func _refresh_squad_rail() -> void:
	for c: Node in _squad_vbox.get_children():
		c.queue_free()
	for i: int in range(_engine.squad.size()):
		var h: Dictionary = _engine.squad[i]
		if not bool(h.get("deployed", false)):
			continue
		var alive: bool = bool(h.get("alive", false))
		var extracted: bool = bool(h.get("extracted", false))
		var is_sel: bool = (i == _engine.selected_hero_index)

		var card: PanelContainer = PanelContainer.new()
		var bcol: Color = GothicStyle.GOLD_BRIGHT if is_sel else (GothicStyle.GOLD_DARK if alive else Color(0.32, 0.14, 0.14))
		var bgcol: Color = Color(0.09, 0.22, 0.14) if is_sel else Color(0.04, 0.06, 0.06)
		var csb: StyleBoxFlat = GothicStyle.make_panel_style(0.84 if alive else 0.50, bcol, 2 if is_sel else 1, 4, bgcol)
		csb.content_margin_left = 6
		csb.content_margin_right = 7
		csb.content_margin_top = 4
		csb.content_margin_bottom = 4
		card.add_theme_stylebox_override("panel", csb)
		if alive and not extracted:
			card.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
			var idx_copy: int = i
			card.gui_input.connect(func(ev: InputEvent) -> void:
				if ev is InputEventMouseButton and (ev as InputEventMouseButton).pressed and (ev as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
					GothicStyle.play_click_safe(self)
					_engine.select_hero(idx_copy)
					_focus_selected_hero()
			)
		_squad_vbox.add_child(card)

		var row: HBoxContainer = HBoxContainer.new()
		row.add_theme_constant_override("separation", 7)
		row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		card.add_child(row)

		var tex: TextureRect = TextureRect.new()
		tex.custom_minimum_size = Vector2(36, 38)
		tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		tex.texture = GothicStyle.load_texture_safe(str(h.get("portrait", "")))
		tex.modulate = Color(1, 1, 1, 1) if alive else Color(0.45, 0.35, 0.35, 0.7)
		tex.mouse_filter = Control.MOUSE_FILTER_IGNORE
		row.add_child(tex)

		var info: VBoxContainer = VBoxContainer.new()
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		info.add_theme_constant_override("separation", 2)
		info.mouse_filter = Control.MOUSE_FILTER_IGNORE
		row.add_child(info)

		var top_r: HBoxContainer = HBoxContainer.new()
		top_r.add_theme_constant_override("separation", 4)
		top_r.mouse_filter = Control.MOUSE_FILTER_IGNORE
		info.add_child(top_r)
		var hk: Label = Label.new()
		hk.text = "[%d]" % (i + 1)
		hk.add_theme_font_size_override("font_size", 9)
		hk.add_theme_color_override("font_color", GothicStyle.GOLD)
		hk.mouse_filter = Control.MOUSE_FILTER_IGNORE
		top_r.add_child(hk)
		var nl: Label = Label.new()
		var short_name: String = str(h.get("name", ""))
		if " " in short_name:
			short_name = short_name.get_slice(" ", 1)
		nl.text = short_name
		nl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		nl.clip_text = true
		nl.add_theme_font_size_override("font_size", 11)
		nl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT if is_sel else GothicStyle.IVORY)
		nl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		top_r.add_child(nl)

		# HP mini bar
		var hp: int = maxi(0, int(h.get("hp", 0)))
		var mhp: int = maxi(1, int(h.get("max_hp", 100)))
		var shield: int = int(h.get("shield", 0))
		var bar: ProgressBar = ProgressBar.new()
		bar.custom_minimum_size = Vector2(0, 5)
		bar.show_percentage = false
		bar.max_value = float(mhp)
		bar.value = float(hp)
		bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var bg_sb: StyleBoxFlat = StyleBoxFlat.new()
		bg_sb.bg_color = Color(0.10, 0.12, 0.12)
		var fg_sb: StyleBoxFlat = StyleBoxFlat.new()
		fg_sb.bg_color = Color(0.24, 0.84, 0.46) if hp > mhp * 0.35 else GothicStyle.CRIMSON
		bar.add_theme_stylebox_override("background", bg_sb)
		bar.add_theme_stylebox_override("fill", fg_sb)
		info.add_child(bar)

		var bot_r: HBoxContainer = HBoxContainer.new()
		bot_r.add_theme_constant_override("separation", 4)
		bot_r.mouse_filter = Control.MOUSE_FILTER_IGNORE
		info.add_child(bot_r)
		var stat_t: Label = Label.new()
		if not alive:
			stat_t.text = "FALLEN"
			stat_t.add_theme_color_override("font_color", GothicStyle.CRIMSON)
		elif extracted:
			stat_t.text = "EXTRACTED"
			stat_t.add_theme_color_override("font_color", GothicStyle.CYAN)
		else:
			stat_t.text = "%d/%d%s" % [hp, mhp, (" +%dS" % shield) if shield > 0 else ""]
			stat_t.add_theme_color_override("font_color", GothicStyle.MUTED.lightened(0.2))
		stat_t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		stat_t.add_theme_font_size_override("font_size", 9)
		stat_t.mouse_filter = Control.MOUSE_FILTER_IGNORE
		bot_r.add_child(stat_t)

		if alive and not extracted:
			var ap: int = int(h.get("ap", 0))
			var max_ap_card: int = maxi(3, int(h.get("max_ap", 3)))
			var ap_row: HBoxContainer = HBoxContainer.new()
			ap_row.add_theme_constant_override("separation", 3)
			ap_row.alignment = BoxContainer.ALIGNMENT_END
			ap_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
			for p_idx: int in range(maxi(ap, max_ap_card)):
				var pip_rect: ColorRect = ColorRect.new()
				pip_rect.custom_minimum_size = Vector2(7, 7)
				pip_rect.size_flags_vertical = Control.SIZE_SHRINK_CENTER
				pip_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
				if p_idx < ap:
					pip_rect.color = GothicStyle.CYAN if p_idx >= max_ap_card else GothicStyle.GOLD_BRIGHT
				else:
					pip_rect.color = Color(0.24, 0.26, 0.24, 0.8)
				ap_row.add_child(pip_rect)
			bot_r.add_child(ap_row)


func _refresh_reserve_drawer() -> void:
	var count: int = _engine.reserve_squad.size()
	_reserve_toggle_btn.visible = (count > 0)
	_reserve_toggle_btn.text = "%s RESERVE PODS (%d) • 2 CP" % ["^" if _reserve_expanded else "v", count]
	_reserve_drawer.visible = _reserve_expanded and count > 0
	for c: Node in _reserve_drawer.get_children():
		c.queue_free()
	if not _reserve_drawer.visible:
		return
	for i: int in range(count):
		var r: Dictionary = _engine.reserve_squad[i]
		var btn: Button = Button.new()
		btn.text = "DROP: %s" % str(r.get("name", ""))
		btn.custom_minimum_size = Vector2(196, 30)
		var active_pick: bool = (_engine.action_mode == "deploy_reserve" and _engine.selected_reserve_index == i)
		var can_afford: bool = (_engine.command_points >= BattleEngine.RESERVE_DROP_CP_COST)
		btn.disabled = not can_afford
		GothicStyle.apply_button_theme(btn, active_pick or can_afford, false, 10)
		var r_idx: int = i
		btn.pressed.connect(func() -> void:
			GothicStyle.play_click_safe(self)
			_engine.select_reserve(r_idx)
		)
		_reserve_drawer.add_child(btn)


func _refresh_auspex_intel() -> void:
	for c: Node in _intel_vbox.get_children():
		c.queue_free()

	var hpos: Vector2i = _engine.hovered_tile
	if hpos.x >= 0 and hpos.y >= 0:
		var preview: Dictionary = _engine.preview_attack(hpos)
		if not preview.is_empty():
			_intel_vbox.add_child(GothicStyle.make_section_title("TARGETING SOLUTION", 10, GothicStyle.GOLD_BRIGHT))
			var tgt: Label = Label.new()
			tgt.text = "%s  •  %s" % [str(preview.get("target_name", "")), str(preview.get("skill_name", ""))]
			tgt.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			tgt.add_theme_font_size_override("font_size", 11)
			tgt.add_theme_color_override("font_color", GothicStyle.IVORY)
			_intel_vbox.add_child(tgt)

			var dmg_lbl: Label = Label.new()
			dmg_lbl.text = "DMG: %d–%d   HIT: %d%%   CRIT: %d%%" % [
				int(preview.get("min_dmg", 0)), int(preview.get("max_dmg", 0)),
				int(preview.get("hit_chance", 0)), int(preview.get("crit_chance", 0))
			]
			dmg_lbl.add_theme_font_size_override("font_size", 11)
			dmg_lbl.add_theme_color_override("font_color", GothicStyle.AMBER)
			_intel_vbox.add_child(dmg_lbl)

			var cov_lbl: Label = Label.new()
			cov_lbl.text = "Cover: %s  •  AP Pierced: %d" % [str(preview.get("cover_label", "Open")), int(preview.get("armor_pierce", 0))]
			cov_lbl.add_theme_font_size_override("font_size", 10)
			cov_lbl.add_theme_color_override("font_color", GothicStyle.CYAN if bool(preview.get("is_flanking", false)) else GothicStyle.MUTED)
			_intel_vbox.add_child(cov_lbl)

			if bool(preview.get("high_ground", false)):
				var hg_badge: PanelContainer = PanelContainer.new()
				var hgsb: StyleBoxFlat = GothicStyle.make_panel_style(0.95, GothicStyle.GOLD_BRIGHT, 1, 3, Color(0.18, 0.14, 0.03))
				hgsb.content_margin_left = 6
				hgsb.content_margin_right = 6
				hgsb.content_margin_top = 3
				hgsb.content_margin_bottom = 3
				hg_badge.add_theme_stylebox_override("panel", hgsb)
				var hgt: Label = Label.new()
				hgt.text = "HIGH GROUND (+15% DMG, +10% CRIT, +1 RNG)"
				hgt.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
				hgt.add_theme_font_size_override("font_size", 9)
				hgt.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
				hg_badge.add_child(hgt)
				_intel_vbox.add_child(hg_badge)
			return

		var enemy: Dictionary = _engine.get_enemy_at(hpos)
		if not enemy.is_empty():
			_intel_vbox.add_child(GothicStyle.make_section_title(str(enemy.get("name", "")).to_upper(), 11, GothicStyle.CRIMSON.lightened(0.28)))
			var es: Label = Label.new()
			es.text = "HP %d/%d  •  ARM %d  •  DMG %d" % [int(enemy.get("hp", 0)), int(enemy.get("max_hp", 1)), int(enemy.get("armor", 0)), int(enemy.get("base_damage", 0))]
			es.add_theme_font_size_override("font_size", 10)
			es.add_theme_color_override("font_color", GothicStyle.IVORY)
			_intel_vbox.add_child(es)
			var tel: Label = Label.new()
			tel.text = "Intent: %s (%s)" % [str(enemy.get("telegraph_name", "Attack")), str(enemy.get("telegraph_shape", "single")).to_upper()]
			tel.add_theme_font_size_override("font_size", 10)
			tel.add_theme_color_override("font_color", GothicStyle.AMBER)
			_intel_vbox.add_child(tel)
			return

	# Default compact tile & high ground readout
	var hero: Dictionary = _engine.get_selected_hero()
	if not hero.is_empty():
		var hp_pos: Vector2i = hero.get("pos", Vector2i.ZERO)
		var h_elev: int = _engine.get_tile_elevation(hp_pos)
		_intel_vbox.add_child(GothicStyle.make_section_title("TACTICAL READOUT", 10, GothicStyle.GOLD))
		var info_l: Label = Label.new()
		info_l.text = "Unit Elev: +%d  •  Enemies: %d\nHover enemy to compute shot odds." % [h_elev, _count_alive_enemies()]
		info_l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		info_l.add_theme_font_size_override("font_size", 10)
		info_l.add_theme_color_override("font_color", GothicStyle.MUTED.lightened(0.18))
		_intel_vbox.add_child(info_l)


func _count_alive_enemies() -> int:
	var n: int = 0
	for e: Dictionary in _engine.enemies:
		if bool(e.get("alive", false)):
			n += 1
	return n


func _refresh_bottom_dock() -> void:
	var hero: Dictionary = _engine.get_selected_hero()
	for c: Node in _dock_actions_hbox.get_children():
		c.queue_free()
	for c: Node in _dock_ap_hbox.get_children():
		c.queue_free()
	if hero.is_empty():
		return

	_dock_portrait.texture = GothicStyle.load_texture_safe(str(hero.get("portrait", "")))
	_dock_name_lbl.text = str(hero.get("name", ""))
	_dock_stats_lbl.text = "HP %d/%d  •  ARM %d" % [int(hero.get("hp", 0)), int(hero.get("max_hp", 100)), int(hero.get("armor", 0))]

	var ap: int = int(hero.get("ap", 0))
	var max_ap: int = maxi(3, int(hero.get("max_ap", 3)))
	var ap_lbl_tag: Label = Label.new()
	ap_lbl_tag.text = "AP:"
	ap_lbl_tag.add_theme_font_size_override("font_size", 10)
	ap_lbl_tag.add_theme_color_override("font_color", GothicStyle.MUTED)
	_dock_ap_hbox.add_child(ap_lbl_tag)
	for i: int in range(maxi(ap, max_ap)):
		var pip: ColorRect = ColorRect.new()
		pip.custom_minimum_size = Vector2(11, 8)
		pip.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		if i < ap:
			pip.color = GothicStyle.CYAN if i >= max_ap else GothicStyle.GOLD_BRIGHT
		else:
			pip.color = Color(0.24, 0.26, 0.24, 0.85)
		_dock_ap_hbox.add_child(pip)

	var can_act: bool = (_engine.phase == "squad" and _engine.mission_status == "active" and bool(hero.get("alive", false)) and ap > 0)
	var is_dash: bool = bool(hero.get("has_moved", false))
	var force_armed: bool = bool(hero.get("force_strike_armed", false))

	_add_action_btn("M", "DASH" if is_dash else "MOVE", _engine.action_mode == "move", can_act, GothicStyle.CYAN, "Dash again!" if is_dash else "Advance to reachable tile.", func() -> void:
		_engine.set_action_mode("move")
	)
	_add_action_btn("F", "ATTACK", _engine.action_mode == "attack" and not force_armed, can_act, GothicStyle.AMBER, "100%% Hit weapon fire (DMG %d, RNG %d, +1 Stun)." % [int(hero.get("base_damage", 20)), int(hero.get("weapon_range", 4))], func() -> void:
		_engine.set_action_mode("attack")
	)
	var force_usable: bool = force_armed or (can_act and _engine.command_points >= BattleEngine.FORCE_STRIKE_CP_COST)
	_add_action_btn("K", "FORCE", force_armed, force_usable, Color(1.0, 0.90, 0.24), "Force Strike (1 CP): +12 DMG & +2 Stun on next basic shot!", func() -> void:
		_engine.toggle_force_strike()
	, "ON" if force_armed else "1CP")

	var cds: Dictionary = hero.get("cooldowns", {}) as Dictionary
	for sk_var: Variant in hero.get("skills", []):
		if not (sk_var is Dictionary):
			continue
		var sk: Dictionary = sk_var as Dictionary
		var sid: String = str(sk.get("id", ""))
		var cd: int = int(cds.get(sid, 0))
		var ap_cost: int = int(sk.get("ap_cost", 1))
		var cp_cost: int = int(sk.get("cp_cost", 0))
		var usable: bool = can_act and cd <= 0 and ap >= ap_cost and _engine.command_points >= cp_cost
		var active: bool = (_engine.action_mode == "skill" and _engine.selected_skill_id == sid)
		var label_short: String = str(sk.get("name", "")).to_upper()
		if label_short.length() > 10:
			label_short = label_short.get_slice(" ", 0)
		var tip: String = "%s\n%s\nCost: %d AP%s • CD: %dt" % [
			str(sk.get("name", "")), str(sk.get("description", "")),
			ap_cost, (" • %d CP" % cp_cost) if cp_cost > 0 else "", int(sk.get("cooldown", 1))
		]
		var low_cp: bool = (cd <= 0 and ap >= ap_cost and _engine.command_points < cp_cost)
		var cd_tag: String = ("CD %d" % cd) if cd > 0 else ("LOW CP" if low_cp else (("%dCP" % cp_cost) if cp_cost > 0 else ""))
		_add_action_btn(str(sk.get("hotkey", "")), label_short, active, usable, sk.get("color", GothicStyle.GOLD), tip, func() -> void:
			_engine.select_skill(sid)
		, cd_tag)

	var aegis_cd: int = int(hero.get("aegis_cd", 0))
	var aegis_cost: int = _engine.get_aegis_cp_cost()
	var aegis_gain: int = BattleEngine.AEGIS_SHIELD_DEATHWING if str(hero.get("wing", "")) == "deathwing" else BattleEngine.AEGIS_SHIELD_BASE
	var aegis_usable: bool = can_act and aegis_cd <= 0 and _engine.command_points >= aegis_cost
	var aegis_tag: String = ("CD %d" % aegis_cd) if aegis_cd > 0 else ("0CP" if aegis_cost == 0 else ("%dCP" % aegis_cost))
	_add_action_btn("T", "AEGIS", false, aegis_usable, GothicStyle.CYAN, "Aegis Shield (1 AP, %s, CD 1t): +%d Shield!" % [aegis_tag, aegis_gain], func() -> void:
		_engine.use_aegis_shield()
	, aegis_tag)

	_add_action_btn("O", "OW", _engine.action_mode == "overwatch", can_act, GothicStyle.GOLD, "Overwatch: Reaction fire +15 Shield when enemies advance or attack.", func() -> void:
		_engine.set_action_mode("overwatch")
	)
	_add_action_btn("B", "MELTA", _engine.action_mode == "plant_bomb", can_act, Color(1.0, 0.45, 0.16), "Plant Melta Bomb within range 2 (120 DMG next turn — destroys Bases!).", func() -> void:
		_engine.set_action_mode("plant_bomb")
	)
	var beacon_ready: bool = (_engine.phase == "squad" and _engine.mission_status == "active" and bool(hero.get("alive", false)) and not bool(_engine._beacon_deployed_this_turn))
	_add_action_btn("V", "BEACON", _engine.action_mode == "deploy_beacon", beacon_ready, GothicStyle.CYAN, "FREE (0 AP, 1/turn): Deploy orbital Drop Beacon within range 6.", func() -> void:
		_engine.set_action_mode("deploy_beacon")
	, "0AP")

	var stim_cd: int = int(hero.get("med_stim_cd", 0))
	var stim_low_cp: bool = (stim_cd <= 0 and ap >= 1 and _engine.command_points < BattleEngine.MED_STIM_CP_COST)
	var stim_usable: bool = can_act and stim_cd <= 0 and _engine.command_points >= BattleEngine.MED_STIM_CP_COST
	var stim_tag: String = ("CD %d" % stim_cd) if stim_cd > 0 else ("LOW CP" if stim_low_cp else "1CP")
	_add_action_btn("G", "STIM", false, stim_usable, Color(0.28, 0.96, 0.58), "Field Med-Stim (1 AP, 1 CP, CD 2t): +35 HP, +15 Shield & Cleanse.", func() -> void:
		_engine.use_med_stim()
	, stim_tag)

	var can_undo: bool = _engine.can_undo_move()
	_add_action_btn("U", "UNDO", false, can_undo, Color(0.56, 0.88, 1.0), "Undo last move and restore AP.", func() -> void:
		_engine.undo_last_move()
	)


func _add_action_btn(
	hotkey: String,
	label_txt: String,
	is_active: bool,
	is_enabled: bool,
	accent: Color,
	tooltip: String,
	cb: Callable,
	badge_txt: String = ""
) -> void:
	var btn: Button = Button.new()
	btn.custom_minimum_size = Vector2(64, 56)
	btn.tooltip_text = tooltip
	btn.disabled = not is_enabled
	var top_line: String = "[%s]" % hotkey if badge_txt.is_empty() else "[%s] %s" % [hotkey, badge_txt]
	btn.text = "%s\n%s" % [top_line, label_txt]
	GothicStyle.apply_button_theme(btn, is_active, false, 9)
	if is_active:
		var asb: StyleBoxFlat = GothicStyle.make_button_style("normal", true, false, 4)
		asb.border_color = accent.lightened(0.25)
		asb.set_border_width_all(2)
		asb.content_margin_left = 5
		asb.content_margin_right = 5
		btn.add_theme_stylebox_override("normal", asb)
	else:
		var nsb: StyleBoxFlat = GothicStyle.make_button_style("normal" if is_enabled else "disabled", false, false, 4)
		if is_enabled:
			nsb.border_color = Color(accent.r, accent.g, accent.b, 0.72)
		nsb.content_margin_left = 5
		nsb.content_margin_right = 5
		btn.add_theme_stylebox_override("normal", nsb)
	btn.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		cb.call()
	)
	_dock_actions_hbox.add_child(btn)


func _on_log_added(entry: Dictionary) -> void:
	if _log_vbox == null:
		return
	var raw_txt: String = str(entry.get("text", ""))
	var lbl: Label = Label.new()
	lbl.text = "[T%d] %s" % [int(entry.get("turn", 1)), raw_txt]
	lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	lbl.add_theme_font_size_override("font_size", 9)
	lbl.add_theme_color_override("font_color", entry.get("color", GothicStyle.IVORY) as Color)
	_log_vbox.add_child(lbl)
	if _log_vbox.get_child_count() > 28:
		_log_vbox.get_child(0).queue_free()
	call_deferred("_scroll_log_bottom")

	if not ("--qa-capture" in OS.get_cmdline_user_args()):
		var up: String = raw_txt.to_upper()
		if up.contains("CANCEL") and (up.contains("STUN") or up.contains("SLAM") or up.contains("CHARGE")):
			show_action_toast("STUN CANCEL! Enemy charge broken!", false)
		elif up.contains("LOW CP") or up.contains("INSUFFICIENT CP") or up.contains("NOT ENOUGH CP"):
			show_action_toast("LOW CP", true)


func _on_vfx_toast_check(event: Dictionary) -> void:
	if "--qa-capture" in OS.get_cmdline_user_args():
		return
	var txt: String = str(event.get("text", "")).to_upper()
	if txt.contains("STUN CANCEL"):
		show_action_toast("STUN CANCEL!", false)
	elif txt.contains("LOW CP"):
		show_action_toast("LOW CP", true)


func _on_pod_activated(_pod_id: int, enemy_count: int) -> void:
	if "--qa-capture" in OS.get_cmdline_user_args():
		return
	show_action_toast("POD ENGAGED (%d FOES)! FULL 3/3 SQUAD AP REFILLED!" % enemy_count, false, 3.6)


func _rebuild_log_full() -> void:
	if _log_vbox == null or _engine == null:
		return
	for c: Node in _log_vbox.get_children():
		c.queue_free()
	var start_idx: int = maxi(0, _engine.combat_log.size() - 18)
	for i: int in range(start_idx, _engine.combat_log.size()):
		_on_log_added(_engine.combat_log[i])


func _scroll_log_bottom() -> void:
	if _log_scroll != null:
		var bar: VScrollBar = _log_scroll.get_v_scroll_bar()
		if bar != null:
			_log_scroll.scroll_vertical = int(bar.max_value)


func _on_phase_changed(new_phase: String, _turn: int, banner_text: String) -> void:
	if new_phase == "squad" or new_phase == "enemies":
		show_phase_banner(banner_text, new_phase == "enemies")
	update_all()


func _on_end_turn_pressed() -> void:
	if _engine == null or _engine.phase != "squad" or _engine.mission_status != "active":
		return
	GothicStyle.play_click_safe(self)
	var parent_node: Node = get_parent()
	if parent_node != null and parent_node.has_method("request_end_turn"):
		parent_node.call("request_end_turn")
	else:
		_engine.end_squad_turn()


func _focus_selected_hero() -> void:
	if _engine == null or _camera_rig == null:
		return
	var h: Dictionary = _engine.get_selected_hero()
	if h.is_empty():
		return
	var p: Vector2i = h.get("pos", Vector2i.ZERO)
	var elev: int = _engine.get_tile_elevation(p)
	var wp: Vector3 = Vector3((float(p.x) - 8.5) * 2.0, float(elev) * 0.95, (float(p.y) - 6.5) * 2.0)
	var gd: Node = get_node_or_null("/root/GameData")
	if gd != null and gd.has_method("grid_to_world"):
		wp = gd.call("grid_to_world", p, elev) as Vector3
	if _camera_rig.has_method("focus_world"):
		_camera_rig.call("focus_world", wp)


func _on_next_operation() -> void:
	if has_node("/root/CampaignManager") and _engine != null:
		var cm: Node = get_node("/root/CampaignManager")
		cm.set("pending_mission_index", clampi(_engine.mission_index + 1, 0, 3))
	get_tree().change_scene_to_file("res://scenes/war_room.tscn")


func _on_retry_operation() -> void:
	get_tree().change_scene_to_file("res://scenes/battlefield.tscn")
