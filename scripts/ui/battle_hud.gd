class_name BattleHud
extends CanvasLayer

var _engine: BattleEngine = null
var _camera_rig: Node = null

# Zone 1: Top-Left Objective Ribbon
var _obj_title_lbl: Label
var _obj_counter_lbl: Label
var _obj_chevron_btn: Button
var _obj_detail_panel: PanelContainer
var _obj_detail_expanded: bool = false
var _obj_badges_vbox: VBoxContainer
var _diff_btn: Button

# Zone 2: Top-Center Circular Threat / Warp Surge Medallion
var _medallion_panel: PanelContainer
var _threat_pct_lbl: Label
var _turn_sub_lbl: Label
var _cp_lbl: Label

# Zone 3: Top-Right Utility Icon Strip + END TURN
var _intel_drawer_btn: Button
var _reserve_toggle_btn: Button
var _reserve_popover: PanelContainer
var _reserve_vbox: VBoxContainer
var _reserve_open: bool = false
var _intel_popover: PanelContainer
var _intel_open: bool = false
var _intel_vbox: VBoxContainer
var _log_vbox: VBoxContainer
var _log_scroll: ScrollContainer
var _end_turn_btn: Button

# Zone 4: Mid-Left Compact Squad Rail
var _squad_vbox: VBoxContainer

# Zone 5: Bottom-Left Heroic Active Hero Card (with portrait overflow)
var _hero_portrait_rect: TextureRect
var _hero_name_lbl: Label
var _hero_class_lbl: Label
var _hero_hp_lbl: Label
var _hero_cp_lbl: Label
var _hero_ap_lbl: Label
var _hero_wpn_lbl: Label

# Zone 6: Bottom-Center Contextual Command Dock
var _dock_mode_lbl: Label
var _dock_desc_lbl: Label
var _dock_actions_hbox: HBoxContainer
var _hovered_action_title: String = ""
var _hovered_action_desc: String = ""

# Zone 7: Bottom-Right Compact Enemy Roster Rail
var _enemy_boss_card: PanelContainer
var _enemy_boss_name_lbl: Label
var _enemy_boss_meta_lbl: Label
var _enemy_list_vbox: VBoxContainer

# Overlays & Banners
var _banner_panel: PanelContainer
var _banner_lbl: Label
var _banner_tween: Tween = null
var _toast_panel: PanelContainer = null
var _toast_lbl: Label = null
var _toast_tween: Tween = null
var _fade_tween: Tween = null

var _end_turn_highlight: bool = false
var _end_turn_default_style: StyleBoxTexture = null
var _end_turn_pulse_style: StyleBoxFlat = null
var _pulse_time: float = 0.0
var _onboarding_shown: bool = false

var _pause_layer: CanvasLayer
var _help_layer: CanvasLayer
var _settings_dlg: SettingsDialog
var _codex_dlg: CodexPanel
var _result_overlay: ResultOverlay
var _tutorial_coach: TutorialCoach
var _stim_confirm_until: float = 0.0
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
		_end_turn_pulse_style.border_color = GothicStyle.ICE_CYAN.lerp(GothicStyle.GOLD_BRIGHT, w)
		_end_turn_pulse_style.bg_color = Color(0.06, 0.24, 0.34, 0.94).lerp(Color(0.24, 0.30, 0.10, 0.98), w * 0.65)
		_end_turn_btn.add_theme_color_override("font_color", Color(0.86, 0.98, 1.0).lerp(GothicStyle.GOLD_BRIGHT, w))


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
		if not _engine.vfx_triggered.is_connected(_on_vfx_toast_check):
			_engine.vfx_triggered.connect(_on_vfx_toast_check)
		if _engine.has_signal("pod_activated") and not _engine.pod_activated.is_connected(_on_pod_activated):
			_engine.pod_activated.connect(_on_pod_activated)
	_rebuild_log_full()
	update_all()

	var qa_mode: bool = "--qa-capture" in OS.get_cmdline_user_args()
	var qa_any: bool = qa_mode or ("--qa-cutscene-verify" in OS.get_cmdline_user_args()) or ("--qa-base-target-verify" in OS.get_cmdline_user_args()) or ("--qa-gameplay-reel" in OS.get_cmdline_user_args())
	if _engine != null:
		if not _engine.unit_moved.is_connected(_on_tutorial_unit_moved):
			_engine.unit_moved.connect(_on_tutorial_unit_moved)
		if not _engine.vfx_triggered.is_connected(_on_tutorial_vfx):
			_engine.vfx_triggered.connect(_on_tutorial_vfx)
	if not qa_any and not _onboarding_shown and _engine != null and _engine.mission_index == 0 and _engine.turn_number == 1 and _engine.phase == "squad":
		var show_tut: bool = true
		if is_inside_tree() and has_node("/root/CampaignManager"):
			var st: Dictionary = get_node("/root/CampaignManager").get("settings") as Dictionary
			if st != null:
				show_tut = bool(st.get("show_tutorial", true))
		_onboarding_shown = true
		if show_tut and _tutorial_coach != null:
			_tutorial_coach.start_tutorial()
		else:
			show_action_toast("3 AP • 100% HIT! Break STUN to EXECUTE (+1 Squad AP) • [R] Orbital Cannon", false, 4.6)


func set_cinematic_fade(faded: bool) -> void:
	if _hud_root == null:
		return
	if _fade_tween != null and _fade_tween.is_valid():
		_fade_tween.kill()
	_fade_tween = create_tween()
	_fade_tween.tween_property(_hud_root, "modulate:a", 0.0 if faded else 1.0, 0.24)


func _build_hud() -> void:
	_hud_root = Control.new()
	_hud_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_hud_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_hud_root)

	_build_zone1_objective_ribbon()
	_build_zone2_warp_medallion()
	_build_zone3_top_right_utility()
	_build_zone4_squad_rail()
	_build_zone5_heroic_card()
	_build_zone6_command_dock()
	_build_zone7_enemy_roster()
	_build_phase_banner()
	_build_action_toast()
	_tutorial_coach = TutorialCoach.new()
	_tutorial_coach.name = "TutorialCoach"
	_hud_root.add_child(_tutorial_coach)


# ---------- Zone 1: Top-Left Objective Ribbon ----------
func _build_zone1_objective_ribbon() -> void:
	var holder: VBoxContainer = VBoxContainer.new()
	holder.position = Vector2(12, 8)
	holder.add_theme_constant_override("separation", 4)
	holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_root.add_child(holder)

	var ribbon: PanelContainer = PanelContainer.new()
	ribbon.custom_minimum_size = Vector2(336, 40)
	var rsb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, GothicStyle.ICE_CYAN, 0.86, 10, 2)
	rsb.content_margin_left = 10
	rsb.content_margin_right = 10
	rsb.content_margin_top = 5
	rsb.content_margin_bottom = 5
	ribbon.add_theme_stylebox_override("panel", rsb)
	holder.add_child(ribbon)

	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	row.alignment = BoxContainer.ALIGNMENT_BEGIN
	ribbon.add_child(row)

	var step_badge: PanelContainer = PanelContainer.new()
	step_badge.custom_minimum_size = Vector2(24, 24)
	step_badge.add_theme_stylebox_override("panel", GothicStyle.make_circle_badge_style(Color(0.05, 0.24, 0.34, 0.96), GothicStyle.ICE_CYAN_BRIGHT, 2))
	var step_lbl: Label = Label.new()
	step_lbl.text = "1"
	step_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	step_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	step_lbl.add_theme_font_override("font", GothicStyle.get_header_font())
	step_lbl.add_theme_font_size_override("font_size", 11)
	step_lbl.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
	step_badge.add_child(step_lbl)
	row.add_child(step_badge)

	_obj_title_lbl = Label.new()
	_obj_title_lbl.text = "DESTROY ORK BASTIONS"
	_obj_title_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_obj_title_lbl.clip_text = true
	_obj_title_lbl.add_theme_font_override("font", GothicStyle.get_ui_font())
	_obj_title_lbl.add_theme_font_size_override("font_size", 12)
	_obj_title_lbl.add_theme_color_override("font_color", Color(0.92, 0.97, 1.0))
	row.add_child(_obj_title_lbl)

	_obj_counter_lbl = Label.new()
	_obj_counter_lbl.text = "0/3"
	_obj_counter_lbl.add_theme_font_override("font", GothicStyle.get_header_font())
	_obj_counter_lbl.add_theme_font_size_override("font_size", 13)
	_obj_counter_lbl.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
	row.add_child(_obj_counter_lbl)

	_obj_chevron_btn = Button.new()
	_obj_chevron_btn.text = "v"
	_obj_chevron_btn.tooltip_text = "Toggle Operation Details & Difficulty"
	_obj_chevron_btn.custom_minimum_size = Vector2(24, 24)
	_obj_chevron_btn.add_theme_stylebox_override("normal", GothicStyle.make_circle_badge_style(Color(0.05, 0.22, 0.34, 0.95), GothicStyle.ICE_CYAN, 1))
	_obj_chevron_btn.add_theme_stylebox_override("hover", GothicStyle.make_circle_badge_style(Color(0.10, 0.38, 0.52, 0.98), GothicStyle.ICE_CYAN_BRIGHT, 1))
	_obj_chevron_btn.add_theme_stylebox_override("pressed", GothicStyle.make_circle_badge_style(Color(0.04, 0.16, 0.24, 0.98), GothicStyle.ICE_CYAN, 2))
	_obj_chevron_btn.add_theme_font_size_override("font_size", 10)
	_obj_chevron_btn.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
	_obj_chevron_btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	_obj_chevron_btn.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		_obj_detail_expanded = not _obj_detail_expanded
		_obj_detail_panel.visible = _obj_detail_expanded
		_obj_chevron_btn.text = "^" if _obj_detail_expanded else "v"
	)
	row.add_child(_obj_chevron_btn)

	_obj_detail_panel = PanelContainer.new()
	_obj_detail_panel.visible = false
	_obj_detail_panel.custom_minimum_size = Vector2(290, 0)
	var dsb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, GothicStyle.GOLD_DARK, 0.90, 8, 1)
	_obj_detail_panel.add_theme_stylebox_override("panel", dsb)
	holder.add_child(_obj_detail_panel)

	var dv: VBoxContainer = VBoxContainer.new()
	dv.add_theme_constant_override("separation", 5)
	_obj_detail_panel.add_child(dv)

	_obj_badges_vbox = VBoxContainer.new()
	_obj_badges_vbox.add_theme_constant_override("separation", 4)
	dv.add_child(_obj_badges_vbox)

	_diff_btn = Button.new()
	_diff_btn.text = "SCOUT (EASY)"
	_diff_btn.tooltip_text = "Click to adjust crusade difficulty"
	_diff_btn.custom_minimum_size = Vector2(120, 26)
	GothicStyle.apply_button_theme(_diff_btn, false, false, 10)
	_diff_btn.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		_settings_dlg.open()
	)
	dv.add_child(_diff_btn)


# ---------- Zone 2: Top-Center Circular Warp/Threat Medallion ----------
func _build_zone2_warp_medallion() -> void:
	var wrap: CenterContainer = CenterContainer.new()
	wrap.set_anchors_preset(Control.PRESET_TOP_WIDE)
	wrap.offset_top = 4
	wrap.offset_bottom = 104
	wrap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_root.add_child(wrap)

	var stack: VBoxContainer = VBoxContainer.new()
	stack.alignment = BoxContainer.ALIGNMENT_CENTER
	stack.add_theme_constant_override("separation", 2)
	stack.mouse_filter = Control.MOUSE_FILTER_IGNORE
	wrap.add_child(stack)

	var cc: CenterContainer = CenterContainer.new()
	cc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	stack.add_child(cc)

	_medallion_panel = PanelContainer.new()
	_medallion_panel.custom_minimum_size = Vector2(76, 76)
	_medallion_panel.tooltip_text = "Warp Surge / Threat Level & Turn Counter"
	var msb: StyleBoxFlat = GothicStyle.make_circle_badge_style(Color(0.08, 0.04, 0.13, 0.94), GothicStyle.WARP_VIOLET, 3)
	msb.shadow_color = Color(GothicStyle.WARP_VIOLET.r, GothicStyle.WARP_VIOLET.g, GothicStyle.WARP_VIOLET.b, 0.45)
	msb.shadow_size = 8
	msb.content_margin_left = 4
	msb.content_margin_right = 4
	msb.content_margin_top = 4
	msb.content_margin_bottom = 4
	_medallion_panel.add_theme_stylebox_override("panel", msb)
	cc.add_child(_medallion_panel)

	var mv: VBoxContainer = VBoxContainer.new()
	mv.alignment = BoxContainer.ALIGNMENT_CENTER
	mv.add_theme_constant_override("separation", -2)
	mv.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_medallion_panel.add_child(mv)

	var th_hdr: Label = Label.new()
	th_hdr.text = "THREAT"
	th_hdr.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	th_hdr.add_theme_font_size_override("font_size", 7)
	th_hdr.add_theme_color_override("font_color", Color(0.82, 0.68, 1.0))
	mv.add_child(th_hdr)

	_threat_pct_lbl = Label.new()
	_threat_pct_lbl.text = "15%"
	_threat_pct_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_threat_pct_lbl.add_theme_font_override("font", GothicStyle.get_header_font())
	_threat_pct_lbl.add_theme_font_size_override("font_size", 17)
	_threat_pct_lbl.add_theme_color_override("font_color", Color(0.95, 0.86, 1.0))
	mv.add_child(_threat_pct_lbl)

	_turn_sub_lbl = Label.new()
	_turn_sub_lbl.text = "T1 • SQUAD"
	_turn_sub_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_turn_sub_lbl.add_theme_font_size_override("font_size", 8)
	_turn_sub_lbl.add_theme_color_override("font_color", Color(0.80, 0.62, 1.0))
	mv.add_child(_turn_sub_lbl)

	var cp_cc: CenterContainer = CenterContainer.new()
	cp_cc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	stack.add_child(cp_cc)
	var cp_pill: PanelContainer = PanelContainer.new()
	var cpsb: StyleBoxFlat = GothicStyle.make_panel_style(0.92, GothicStyle.ICE_CYAN, 1, 10, Color(0.03, 0.10, 0.15))
	cpsb.content_margin_left = 10
	cpsb.content_margin_right = 10
	cpsb.content_margin_top = 1
	cpsb.content_margin_bottom = 1
	cp_pill.add_theme_stylebox_override("panel", cpsb)
	cp_cc.add_child(cp_pill)
	_cp_lbl = Label.new()
	_cp_lbl.text = "CP 6/10"
	_cp_lbl.add_theme_font_size_override("font_size", 10)
	_cp_lbl.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
	cp_pill.add_child(_cp_lbl)


# ---------- Zone 3: Top-Right Utility Icon Strip + END TURN ----------
func _build_zone3_top_right_utility() -> void:
	var holder: VBoxContainer = VBoxContainer.new()
	holder.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	holder.offset_left = -362
	holder.offset_right = -12
	holder.offset_top = 8
	holder.offset_bottom = 420
	holder.add_theme_constant_override("separation", 6)
	holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_root.add_child(holder)

	var bar: PanelContainer = PanelContainer.new()
	var bsb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, GothicStyle.ICE_CYAN, 0.86, 9, 2)
	bsb.content_margin_left = 8
	bsb.content_margin_right = 6
	bsb.content_margin_top = 4
	bsb.content_margin_bottom = 4
	bar.add_theme_stylebox_override("panel", bsb)
	holder.add_child(bar)

	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 4)
	row.alignment = BoxContainer.ALIGNMENT_END
	bar.add_child(row)

	_intel_drawer_btn = _make_util_btn("i", "Toggle Vox Combat Log & Tactical Intel [I]", 30)
	_intel_drawer_btn.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		_intel_open = not _intel_open
		_intel_popover.visible = _intel_open
		if _intel_open:
			_reserve_open = false
			_reserve_popover.visible = false
	)
	row.add_child(_intel_drawer_btn)

	var rot_l: Button = _make_util_btn("<", "Orbit Camera Left [Z]", 28)
	rot_l.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		if _camera_rig != null and _camera_rig.has_method("orbit"):
			_camera_rig.call("orbit", -0.55, 0.0)
	)
	row.add_child(rot_l)

	var rot_r: Button = _make_util_btn(">", "Orbit Camera Right [X]", 28)
	rot_r.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		if _camera_rig != null and _camera_rig.has_method("orbit"):
			_camera_rig.call("orbit", 0.55, 0.0)
	)
	row.add_child(rot_r)

	var center_b: Button = _make_util_btn("O", "Center on Active Hero [C]", 28)
	center_b.pressed.connect(_focus_selected_hero)
	row.add_child(center_b)

	_reserve_toggle_btn = _make_util_btn("PODS:2", "Reserve Drop Pods (2 CP to deploy)", 58)
	_reserve_toggle_btn.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		_reserve_open = not _reserve_open
		_reserve_popover.visible = _reserve_open
		if _reserve_open:
			_intel_open = false
			_intel_popover.visible = false
		_refresh_reserve_drawer()
	)
	row.add_child(_reserve_toggle_btn)

	var help_b: Button = _make_util_btn("?", "Controls & Rules [H]", 28)
	help_b.pressed.connect(toggle_help)
	row.add_child(help_b)

	var pause_b: Button = _make_util_btn("||", "Pause & Settings [Esc]", 28)
	pause_b.pressed.connect(toggle_pause)
	row.add_child(pause_b)

	# Primary Chaos Gate END TURN button anchored far top-right
	_end_turn_btn = Button.new()
	_end_turn_btn.text = "END TURN"
	_end_turn_btn.tooltip_text = "End Squad Turn [SPACE]"
	_end_turn_btn.custom_minimum_size = Vector2(96, 30)
	_end_turn_default_style = GothicStyle.make_chamfer_panel_style(Color(0.05, 0.25, 0.38), GothicStyle.ICE_CYAN_BRIGHT, 0.94, 7, 2)
	_end_turn_default_style.content_margin_left = 10
	_end_turn_default_style.content_margin_right = 10
	_end_turn_default_style.content_margin_top = 4
	_end_turn_default_style.content_margin_bottom = 4
	_end_turn_pulse_style = GothicStyle.make_button_style("normal", true, false, 4)
	_end_turn_pulse_style.border_color = GothicStyle.GOLD_BRIGHT
	_end_turn_pulse_style.bg_color = Color(0.08, 0.28, 0.36, 0.96)
	_end_turn_pulse_style.set_border_width_all(2)
	_end_turn_btn.add_theme_stylebox_override("normal", _end_turn_default_style)
	_end_turn_btn.add_theme_stylebox_override("hover", GothicStyle.make_chamfer_panel_style(Color(0.10, 0.38, 0.56), Color(0.75, 0.98, 1.0), 0.98, 7, 2))
	_end_turn_btn.add_theme_stylebox_override("pressed", GothicStyle.make_chamfer_panel_style(Color(0.04, 0.18, 0.28), GothicStyle.ICE_CYAN, 0.98, 7, 2))
	_end_turn_btn.add_theme_stylebox_override("disabled", GothicStyle.make_chamfer_panel_style(Color(0.05, 0.08, 0.10), Color(0.22, 0.32, 0.38), 0.65, 7, 1))
	_end_turn_btn.add_theme_font_override("font", GothicStyle.get_header_font())
	_end_turn_btn.add_theme_font_size_override("font_size", 11)
	_end_turn_btn.add_theme_color_override("font_color", Color(0.92, 0.99, 1.0))
	_end_turn_btn.add_theme_color_override("font_hover_color", GothicStyle.GOLD_BRIGHT)
	_end_turn_btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	_end_turn_btn.pressed.connect(_on_end_turn_pressed)
	row.add_child(_end_turn_btn)

	# Collapsible Reserve Drop Pods Popover (CLOSED by default)
	_reserve_popover = PanelContainer.new()
	_reserve_popover.visible = false
	_reserve_popover.size_flags_horizontal = Control.SIZE_SHRINK_END
	_reserve_popover.custom_minimum_size = Vector2(224, 0)
	_reserve_popover.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, GothicStyle.ICE_CYAN, 0.92, 9, 2))
	holder.add_child(_reserve_popover)
	_reserve_vbox = VBoxContainer.new()
	_reserve_vbox.add_theme_constant_override("separation", 5)
	_reserve_popover.add_child(_reserve_vbox)

	# Collapsible Vox Log & Auspex Intel Drawer (CLOSED by default -> >85% viewport open!)
	_intel_popover = PanelContainer.new()
	_intel_popover.visible = false
	_intel_popover.size_flags_horizontal = Control.SIZE_SHRINK_END
	_intel_popover.custom_minimum_size = Vector2(268, 0)
	_intel_popover.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, GothicStyle.ICE_CYAN, 0.92, 9, 2))
	holder.add_child(_intel_popover)

	var inner: VBoxContainer = VBoxContainer.new()
	inner.add_theme_constant_override("separation", 6)
	_intel_popover.add_child(inner)
	_intel_vbox = VBoxContainer.new()
	_intel_vbox.add_theme_constant_override("separation", 4)
	inner.add_child(_intel_vbox)
	inner.add_child(GothicStyle.make_divider(GothicStyle.ICE_CYAN, 1))
	inner.add_child(GothicStyle.make_section_title("VOX COMBAT LOG", 10, GothicStyle.ICE_CYAN_BRIGHT))
	_log_scroll = ScrollContainer.new()
	_log_scroll.custom_minimum_size = Vector2(0, 150)
	_log_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	inner.add_child(_log_scroll)
	_log_vbox = VBoxContainer.new()
	_log_vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_log_vbox.add_theme_constant_override("separation", 2)
	_log_scroll.add_child(_log_vbox)


func _make_util_btn(txt: String, tip: String, w: int = 30) -> Button:
	var btn: Button = Button.new()
	btn.text = txt
	btn.tooltip_text = tip
	btn.custom_minimum_size = Vector2(w, 30)
	var ns: StyleBoxFlat = StyleBoxFlat.new()
	ns.bg_color = Color(0.06, 0.14, 0.20, 0.90)
	ns.border_color = Color(GothicStyle.ICE_CYAN.r, GothicStyle.ICE_CYAN.g, GothicStyle.ICE_CYAN.b, 0.55)
	ns.set_border_width_all(1)
	ns.set_corner_radius_all(3)
	ns.content_margin_left = 4
	ns.content_margin_right = 4
	var hs: StyleBoxFlat = ns.duplicate() as StyleBoxFlat
	hs.bg_color = Color(0.10, 0.28, 0.40, 0.96)
	hs.border_color = GothicStyle.ICE_CYAN_BRIGHT
	btn.add_theme_stylebox_override("normal", ns)
	btn.add_theme_stylebox_override("hover", hs)
	btn.add_theme_stylebox_override("pressed", hs)
	btn.add_theme_font_override("font", GothicStyle.get_ui_font())
	btn.add_theme_font_size_override("font_size", 10)
	btn.add_theme_color_override("font_color", Color(0.88, 0.96, 1.0))
	btn.add_theme_color_override("font_hover_color", GothicStyle.ICE_CYAN_BRIGHT)
	btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	return btn


# ---------- Zone 4: Mid-Left Compact Squad Rail ----------
func _build_zone4_squad_rail() -> void:
	_squad_vbox = VBoxContainer.new()
	_squad_vbox.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_squad_vbox.offset_left = 12
	_squad_vbox.offset_right = 192
	_squad_vbox.offset_top = -346
	_squad_vbox.offset_bottom = -138
	_squad_vbox.alignment = BoxContainer.ALIGNMENT_END
	_squad_vbox.add_theme_constant_override("separation", 5)
	_squad_vbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_root.add_child(_squad_vbox)


# ---------- Zone 5: Bottom-Left Active Hero Heroic Card (portrait overflow) ----------
func _build_zone5_heroic_card() -> void:
	var wrap: Control = Control.new()
	wrap.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	wrap.offset_left = 12
	wrap.offset_right = 320
	wrap.offset_top = -126
	wrap.offset_bottom = -10
	wrap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_root.add_child(wrap)

	# Background chamfered card sitting lower so the portrait breaks ABOVE the top edge
	var card: PanelContainer = PanelContainer.new()
	card.position = Vector2(0, 22)
	card.size = Vector2(304, 100)
	var csb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, GothicStyle.ICE_CYAN, 0.90, 10, 2)
	csb.content_margin_left = 98
	csb.content_margin_right = 12
	csb.content_margin_top = 8
	csb.content_margin_bottom = 8
	card.add_theme_stylebox_override("panel", csb)
	wrap.add_child(card)

	var v: VBoxContainer = VBoxContainer.new()
	v.add_theme_constant_override("separation", 3)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	card.add_child(v)

	_hero_name_lbl = Label.new()
	_hero_name_lbl.text = "AZRAEL VARRO"
	_hero_name_lbl.clip_text = true
	_hero_name_lbl.add_theme_font_override("font", GothicStyle.get_header_font())
	_hero_name_lbl.add_theme_font_size_override("font_size", 14)
	_hero_name_lbl.add_theme_color_override("font_color", Color(0.95, 0.99, 1.0))
	v.add_child(_hero_name_lbl)

	_hero_class_lbl = Label.new()
	_hero_class_lbl.text = "DEATHWING • CAPTAIN"
	_hero_class_lbl.clip_text = true
	_hero_class_lbl.add_theme_font_size_override("font_size", 9)
	_hero_class_lbl.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
	v.add_child(_hero_class_lbl)

	v.add_child(GothicStyle.make_divider(GothicStyle.ICE_CYAN, 1))

	var stats_row: HBoxContainer = HBoxContainer.new()
	stats_row.add_theme_constant_override("separation", 8)
	stats_row.alignment = BoxContainer.ALIGNMENT_BEGIN
	stats_row.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(stats_row)

	_hero_hp_lbl = _make_stat_chip(stats_row, "HP", "130", Color(0.32, 0.96, 0.62))
	_hero_cp_lbl = _make_stat_chip(stats_row, "SHD", "0", GothicStyle.ICE_CYAN_BRIGHT)

	# Bold circular AP readout (Chaos Gate signature element)
	var ap_circle: PanelContainer = PanelContainer.new()
	ap_circle.custom_minimum_size = Vector2(40, 40)
	ap_circle.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var ap_sb: StyleBoxFlat = GothicStyle.make_circle_badge_style(Color(0.05, 0.24, 0.36, 0.96), GothicStyle.ICE_CYAN_BRIGHT, 2)
	ap_sb.content_margin_left = 2
	ap_sb.content_margin_right = 2
	ap_sb.content_margin_top = 3
	ap_sb.content_margin_bottom = 2
	ap_circle.add_theme_stylebox_override("panel", ap_sb)
	stats_row.add_child(ap_circle)
	var ap_v: VBoxContainer = VBoxContainer.new()
	ap_v.alignment = BoxContainer.ALIGNMENT_CENTER
	ap_v.add_theme_constant_override("separation", -2)
	ap_circle.add_child(ap_v)
	_hero_ap_lbl = Label.new()
	_hero_ap_lbl.text = "3/3"
	_hero_ap_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hero_ap_lbl.add_theme_font_override("font", GothicStyle.get_header_font())
	_hero_ap_lbl.add_theme_font_size_override("font_size", 10)
	_hero_ap_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	ap_v.add_child(_hero_ap_lbl)
	var ap_sub: Label = Label.new()
	ap_sub.text = "AP"
	ap_sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ap_sub.add_theme_font_size_override("font_size", 7)
	ap_sub.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
	ap_v.add_child(ap_sub)

	_hero_wpn_lbl = _make_stat_chip(stats_row, "DMG", "26", GothicStyle.GOLD_BRIGHT)

	# Portrait frame overflowing ~22px above top panel border!
	var p_frame: PanelContainer = PanelContainer.new()
	p_frame.position = Vector2(6, 0)
	p_frame.size = Vector2(84, 108)
	var pfsb: StyleBoxFlat = StyleBoxFlat.new()
	pfsb.bg_color = Color(0.03, 0.08, 0.11, 0.98)
	pfsb.border_color = GothicStyle.ICE_CYAN_BRIGHT
	pfsb.set_border_width_all(2)
	pfsb.set_corner_radius_all(3)
	pfsb.shadow_color = Color(0.0, 0.0, 0.0, 0.55)
	pfsb.shadow_size = 8
	pfsb.content_margin_left = 2
	pfsb.content_margin_right = 2
	pfsb.content_margin_top = 2
	pfsb.content_margin_bottom = 2
	p_frame.add_theme_stylebox_override("panel", pfsb)
	wrap.add_child(p_frame)

	_hero_portrait_rect = TextureRect.new()
	_hero_portrait_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_hero_portrait_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_hero_portrait_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	p_frame.add_child(_hero_portrait_rect)


func _make_stat_chip(parent: HBoxContainer, tag: String, val: String, col: Color) -> Label:
	var vb: VBoxContainer = VBoxContainer.new()
	vb.alignment = BoxContainer.ALIGNMENT_CENTER
	vb.add_theme_constant_override("separation", -2)
	parent.add_child(vb)
	var tl: Label = Label.new()
	tl.text = tag
	tl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	tl.add_theme_font_size_override("font_size", 8)
	tl.add_theme_color_override("font_color", Color(0.62, 0.78, 0.86))
	vb.add_child(tl)
	var vl: Label = Label.new()
	vl.text = val
	vl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vl.add_theme_font_override("font", GothicStyle.get_ui_font())
	vl.add_theme_font_size_override("font_size", 11)
	vl.add_theme_color_override("font_color", col)
	vb.add_child(vl)
	return vl


# ---------- Zone 6: Bottom-Center Contextual Command Dock ----------
func _build_zone6_command_dock() -> void:
	var anchor: Control = Control.new()
	anchor.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	anchor.offset_left = 316
	anchor.offset_right = -188
	anchor.offset_top = -124
	anchor.offset_bottom = -8
	anchor.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_root.add_child(anchor)

	var center: CenterContainer = CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	anchor.add_child(center)

	var stack: VBoxContainer = VBoxContainer.new()
	stack.alignment = BoxContainer.ALIGNMENT_END
	stack.add_theme_constant_override("separation", 2)
	stack.mouse_filter = Control.MOUSE_FILTER_IGNORE
	center.add_child(stack)

	# Tier 1: Chamfered Mode / Target Banner
	var hdr_cc: CenterContainer = CenterContainer.new()
	hdr_cc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	stack.add_child(hdr_cc)
	var hdr_panel: PanelContainer = PanelContainer.new()
	hdr_panel.custom_minimum_size = Vector2(210, 22)
	var hsb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(Color(0.06, 0.24, 0.36), GothicStyle.ICE_CYAN_BRIGHT, 0.92, 6, 1)
	hsb.content_margin_left = 14
	hsb.content_margin_right = 14
	hsb.content_margin_top = 2
	hsb.content_margin_bottom = 2
	hdr_panel.add_theme_stylebox_override("panel", hsb)
	hdr_cc.add_child(hdr_panel)
	_dock_mode_lbl = Label.new()
	_dock_mode_lbl.text = "MOVE / DASH"
	_dock_mode_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_dock_mode_lbl.add_theme_font_override("font", GothicStyle.get_header_font())
	_dock_mode_lbl.add_theme_font_size_override("font_size", 11)
	_dock_mode_lbl.add_theme_color_override("font_color", Color(0.92, 0.99, 1.0))
	hdr_panel.add_child(_dock_mode_lbl)

	# Tier 2 + 3: Compact Description + Icon-First Ability Tile Row
	var dock: PanelContainer = PanelContainer.new()
	var dsb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, GothicStyle.ICE_CYAN, 0.88, 10, 2)
	dsb.content_margin_left = 10
	dsb.content_margin_right = 10
	dsb.content_margin_top = 5
	dsb.content_margin_bottom = 6
	dock.add_theme_stylebox_override("panel", dsb)
	stack.add_child(dock)

	var dv: VBoxContainer = VBoxContainer.new()
	dv.add_theme_constant_override("separation", 4)
	dock.add_child(dv)

	_dock_desc_lbl = Label.new()
	_dock_desc_lbl.text = "Click a cyan tile to move, or click an enemy to fire (100% HIT)."
	_dock_desc_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_dock_desc_lbl.clip_text = true
	_dock_desc_lbl.add_theme_font_size_override("font_size", 10)
	_dock_desc_lbl.add_theme_color_override("font_color", Color(0.80, 0.92, 0.98))
	dv.add_child(_dock_desc_lbl)

	_dock_actions_hbox = HBoxContainer.new()
	_dock_actions_hbox.alignment = BoxContainer.ALIGNMENT_CENTER
	_dock_actions_hbox.add_theme_constant_override("separation", 3)
	dv.add_child(_dock_actions_hbox)


# ---------- Zone 7: Bottom-Right Compact Enemy Roster Rail ----------
func _build_zone7_enemy_roster() -> void:
	var rail: VBoxContainer = VBoxContainer.new()
	rail.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	rail.offset_left = -188
	rail.offset_right = -12
	rail.offset_top = -320
	rail.offset_bottom = -10
	rail.alignment = BoxContainer.ALIGNMENT_END
	rail.add_theme_constant_override("separation", 4)
	rail.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_root.add_child(rail)

	_enemy_boss_card = PanelContainer.new()
	var bsb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(Color(0.06, 0.11, 0.04), GothicStyle.TOXIC_GREEN, 0.90, 8, 2)
	bsb.content_margin_left = 8
	bsb.content_margin_right = 8
	bsb.content_margin_top = 4
	bsb.content_margin_bottom = 4
	_enemy_boss_card.add_theme_stylebox_override("panel", bsb)
	rail.add_child(_enemy_boss_card)

	var bv: VBoxContainer = VBoxContainer.new()
	bv.add_theme_constant_override("separation", 1)
	bv.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_enemy_boss_card.add_child(bv)
	_enemy_boss_name_lbl = Label.new()
	_enemy_boss_name_lbl.text = "HOSTILE FORCES"
	_enemy_boss_name_lbl.clip_text = true
	_enemy_boss_name_lbl.add_theme_font_override("font", GothicStyle.get_header_font())
	_enemy_boss_name_lbl.add_theme_font_size_override("font_size", 10)
	_enemy_boss_name_lbl.add_theme_color_override("font_color", GothicStyle.TOXIC_GREEN.lightened(0.25))
	bv.add_child(_enemy_boss_name_lbl)
	_enemy_boss_meta_lbl = Label.new()
	_enemy_boss_meta_lbl.text = "ACTIVE TARGETS"
	_enemy_boss_meta_lbl.add_theme_font_size_override("font_size", 8)
	_enemy_boss_meta_lbl.add_theme_color_override("font_color", Color(0.84, 0.94, 0.72))
	bv.add_child(_enemy_boss_meta_lbl)

	var enemy_scroll: ScrollContainer = ScrollContainer.new()
	enemy_scroll.custom_minimum_size = Vector2(182, 224)
	enemy_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	enemy_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	rail.add_child(enemy_scroll)

	_enemy_list_vbox = VBoxContainer.new()
	_enemy_list_vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_enemy_list_vbox.add_theme_constant_override("separation", 4)
	_enemy_list_vbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	enemy_scroll.add_child(_enemy_list_vbox)


func _build_phase_banner() -> void:
	var wrap: CenterContainer = CenterContainer.new()
	wrap.set_anchors_preset(Control.PRESET_TOP_WIDE)
	wrap.offset_top = 112
	wrap.offset_bottom = 172
	wrap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_root.add_child(wrap)

	_banner_panel = PanelContainer.new()
	_banner_panel.visible = false
	_banner_panel.modulate.a = 0.0
	_banner_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, GothicStyle.ICE_CYAN_BRIGHT, 0.94, 10, 2)
	sb.content_margin_left = 36
	sb.content_margin_right = 36
	sb.content_margin_top = 10
	sb.content_margin_bottom = 10
	_banner_panel.add_theme_stylebox_override("panel", sb)
	wrap.add_child(_banner_panel)

	_banner_lbl = Label.new()
	_banner_lbl.text = "TURN 1 — SQUAD PHASE"
	_banner_lbl.add_theme_font_override("font", GothicStyle.get_header_font())
	_banner_lbl.add_theme_font_size_override("font_size", 21)
	_banner_lbl.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
	_banner_panel.add_child(_banner_lbl)


func _build_action_toast() -> void:
	var wrap: CenterContainer = CenterContainer.new()
	wrap.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	wrap.offset_top = -168
	wrap.offset_bottom = -132
	wrap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_root.add_child(wrap)

	_toast_panel = PanelContainer.new()
	_toast_panel.visible = false
	_toast_panel.modulate.a = 0.0
	_toast_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sb: StyleBoxFlat = GothicStyle.make_panel_style(0.90, GothicStyle.ICE_CYAN_BRIGHT, 1, 12, Color(0.03, 0.08, 0.11))
	sb.content_margin_left = 16
	sb.content_margin_right = 16
	sb.content_margin_top = 5
	sb.content_margin_bottom = 5
	_toast_panel.add_theme_stylebox_override("panel", sb)
	wrap.add_child(_toast_panel)

	_toast_lbl = Label.new()
	_toast_lbl.text = ""
	_toast_lbl.add_theme_font_size_override("font_size", 11)
	_toast_lbl.add_theme_color_override("font_color", Color(0.92, 0.98, 1.0))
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
		_go_scene("res://scenes/war_room.tscn", "RETURNING TO WAR ROOM...")
	)
	_result_overlay.main_menu_requested.connect(func() -> void:
		_go_scene("res://scenes/main_menu.tscn", "RETURNING TO MENU...")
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
	pp.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, GothicStyle.ICE_CYAN, 0.96, 12, 2))
	pcc.add_child(pp)
	var pv: VBoxContainer = VBoxContainer.new()
	pv.add_theme_constant_override("separation", 10)
	pp.add_child(pv)
	var pt: Label = GothicStyle.make_section_title("COMMAND PAUSED", 20, GothicStyle.ICE_CYAN_BRIGHT)
	pt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	pv.add_child(pt)
	pv.add_child(GothicStyle.make_divider(GothicStyle.ICE_CYAN, 1))
	_add_pause_btn(pv, "RESUME BATTLE", true, false, toggle_pause)
	_add_pause_btn(pv, "SETTINGS", false, false, func() -> void: _settings_dlg.open())
	_add_pause_btn(pv, "CODEX & TACTICS", false, false, func() -> void: _codex_dlg.open("tactics"))
	_add_pause_btn(pv, "RESTART OPERATION", false, false, _on_retry_operation)
	_add_pause_btn(pv, "RETURN TO WAR ROOM", false, false, func() -> void:
		_go_scene("res://scenes/war_room.tscn", "RETURNING TO WAR ROOM...")
	)
	_add_pause_btn(pv, "MAIN MENU", false, true, func() -> void:
		_go_scene("res://scenes/main_menu.tscn", "RETURNING TO MENU...")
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
	hp.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, GothicStyle.ICE_CYAN, 0.96, 12, 2))
	hcc.add_child(hp)
	var hv: VBoxContainer = VBoxContainer.new()
	hv.add_theme_constant_override("separation", 10)
	hp.add_child(hv)
	hv.add_child(GothicStyle.make_section_title("TACTICAL CONTROLS & 3D RULES", 18, GothicStyle.ICE_CYAN_BRIGHT))
	hv.add_child(GothicStyle.make_divider(GothicStyle.ICE_CYAN, 1))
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
		k.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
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
	var h_btns: HBoxContainer = HBoxContainer.new()
	h_btns.add_theme_constant_override("separation", 8)
	hv.add_child(h_btns)
	var h_replay: Button = Button.new()
	h_replay.text = "REPLAY TUTORIAL"
	h_replay.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h_replay.custom_minimum_size = Vector2(0, 36)
	GothicStyle.apply_chamfer_button_theme(h_replay, false, false, 11)
	h_replay.pressed.connect(func() -> void:
		toggle_help()
		if _tutorial_coach != null:
			_tutorial_coach.start_tutorial()
	)
	h_btns.add_child(h_replay)
	var hclose: Button = Button.new()
	hclose.text = "CLOSE [H]"
	hclose.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hclose.custom_minimum_size = Vector2(0, 36)
	GothicStyle.apply_button_theme(hclose, true, false, 12)
	hclose.pressed.connect(toggle_help)
	h_btns.add_child(hclose)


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
	if _engine == null or _obj_title_lbl == null:
		return
	var is_squad_phase: bool = (_engine.phase == "squad")

	if _diff_btn != null:
		_diff_btn.text = "SCOUT (EASY)" if _engine.difficulty == "scout" else str(_engine.difficulty).to_upper()

	# Zone 2: Threat / Warp Surge Medallion %
	var alert_count: int = 0
	for intent: Dictionary in _engine.enemy_intents:
		if bool(intent.get("is_engaged", false)) or bool(intent.get("is_charged", false)):
			alert_count += 1
	var pct: int = clampi(10 + (_engine.turn_number - 1) * 12 + alert_count * 5, 5, 100)
	_threat_pct_lbl.text = "%d%%" % pct
	_turn_sub_lbl.text = "T%d • %s" % [_engine.turn_number, "SQUAD" if is_squad_phase else "ENEMY"]
	var m_border: Color = GothicStyle.WARP_VIOLET if is_squad_phase else GothicStyle.CRIMSON
	var msb: StyleBoxFlat = GothicStyle.make_circle_badge_style(
		Color(0.08, 0.04, 0.13, 0.94) if is_squad_phase else Color(0.20, 0.04, 0.05, 0.94),
		m_border, 3
	)
	msb.shadow_color = Color(m_border.r, m_border.g, m_border.b, 0.45)
	msb.shadow_size = 8
	_medallion_panel.add_theme_stylebox_override("panel", msb)
	_cp_lbl.text = "CP %d/%d" % [_engine.command_points, _engine.max_command_points]

	# Zone 3: End Turn state
	_end_turn_btn.disabled = (not is_squad_phase) or (_engine.mission_status != "active")
	var all_acted: bool = is_squad_phase and (_engine.mission_status == "active") and (not _has_any_ready_hero())
	_end_turn_highlight = all_acted
	if all_acted:
		_end_turn_btn.text = "END TURN!"
		_end_turn_btn.tooltip_text = "ALL ACTED — END TURN [SPACE]"
		if _end_turn_pulse_style != null:
			_end_turn_btn.add_theme_stylebox_override("normal", _end_turn_pulse_style)
			_end_turn_btn.add_theme_stylebox_override("hover", _end_turn_pulse_style)
	else:
		_end_turn_btn.text = "END TURN"
		_end_turn_btn.tooltip_text = "End Squad Turn [SPACE]"
		if _end_turn_default_style != null:
			_end_turn_btn.add_theme_stylebox_override("normal", _end_turn_default_style)
		_end_turn_btn.add_theme_color_override("font_color", Color(0.92, 0.99, 1.0))

	var res_cnt: int = _engine.reserve_squad.size()
	_reserve_toggle_btn.visible = res_cnt > 0
	_reserve_toggle_btn.text = "PODS:%d" % res_cnt

	_refresh_objectives()
	_refresh_squad_rail()
	_refresh_reserve_drawer()
	_refresh_auspex_intel()
	_refresh_heroic_card()
	_refresh_command_dock()
	_refresh_enemy_roster()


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
	var bcol: Color = GothicStyle.CRIMSON if is_enemy else GothicStyle.ICE_CYAN_BRIGHT
	var bgcol: Color = Color(0.18, 0.04, 0.05) if is_enemy else GothicStyle.SLATE_DARK
	var sb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(bgcol, bcol, 0.94, 10, 2)
	sb.content_margin_left = 36
	sb.content_margin_right = 36
	sb.content_margin_top = 10
	sb.content_margin_bottom = 10
	_banner_panel.add_theme_stylebox_override("panel", sb)
	_banner_lbl.add_theme_color_override("font_color", Color(1.0, 0.56, 0.50) if is_enemy else GothicStyle.ICE_CYAN_BRIGHT)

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
	var bcol: Color = Color(1.0, 0.56, 0.18) if is_warning else GothicStyle.ICE_CYAN_BRIGHT
	var bgcol: Color = Color(0.18, 0.07, 0.03) if is_warning else Color(0.03, 0.08, 0.11)
	var tcol: Color = Color(1.0, 0.88, 0.64) if is_warning else Color(0.92, 0.98, 1.0)
	var sb: StyleBoxFlat = GothicStyle.make_panel_style(0.90, bcol, 1, 12, bgcol)
	sb.content_margin_left = 16
	sb.content_margin_right = 16
	sb.content_margin_top = 5
	sb.content_margin_bottom = 5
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


func is_result_visible() -> bool:
	return _result_overlay != null and _result_overlay.visible


func expand_objectives_panel() -> void:
	_obj_detail_expanded = true
	if _obj_detail_panel != null:
		_obj_detail_panel.visible = true
	if _obj_chevron_btn != null:
		_obj_chevron_btn.text = "^"


func toggle_pause() -> void:
	GothicStyle.play_click_safe(self)
	_help_layer.visible = false
	_pause_layer.visible = not _pause_layer.visible


func toggle_help() -> void:
	GothicStyle.play_click_safe(self)
	_pause_layer.visible = false
	_help_layer.visible = not _help_layer.visible


func is_help_open() -> bool:
	return _help_layer != null and _help_layer.visible


# ---------- Refresh Sections ----------

func _refresh_objectives() -> void:
	for c: Node in _obj_badges_vbox.get_children():
		c.queue_free()
	var map_title: String = str(_engine.map_data.get("title", "OPERATION")).to_upper()
	var total_primary: int = 0
	var done_primary: int = 0
	var bases_left: int = 0
	var structures_left: int = 0
	for obj: Dictionary in _engine.objectives:
		var t: String = str(obj.get("type", ""))
		var done: bool = bool(obj.get("completed", false))
		if t == "base":
			total_primary += 1
			if done:
				done_primary += 1
			else:
				bases_left += 1
		elif t == "destroy_structure":
			total_primary += 1
			if done:
				done_primary += 1
			else:
				structures_left += 1
	if not str(_engine.map_data.get("boss_kind", "")).is_empty():
		total_primary += 1
		if _engine.boss_defeated:
			done_primary += 1

	var obj_type: String = str(_engine.map_data.get("objective_type", ""))
	if obj_type == "recover_cipher_and_extract":
		total_primary = 3
		done_primary = (1 if _engine.relic_recovered else 0) + mini(2, _engine.extracted_heroes.size())
	if total_primary > 0:
		var dir_info: Dictionary = _engine.get_remaining_objective_directive()
		_obj_title_lbl.text = str(dir_info.get("text", map_title))
		_obj_counter_lbl.text = "%d/%d" % [done_primary, total_primary]
	else:
		_obj_title_lbl.text = map_title
		_obj_counter_lbl.text = "%d" % _count_alive_enemies()

	if bases_left > 0 or str(_engine.map_data.get("objective_type", "")) == "destroy_bases_and_boss":
		_obj_badges_vbox.add_child(GothicStyle.make_badge_label("BASES LEFT: %d" % bases_left, GothicStyle.AMBER if bases_left > 0 else GothicStyle.EMERALD_BRIGHT, 10))
	if structures_left > 0:
		_obj_badges_vbox.add_child(GothicStyle.make_badge_label("NODES LEFT: %d" % structures_left, GothicStyle.WARP_VIOLET if structures_left > 0 else GothicStyle.EMERALD_BRIGHT, 10))
	if str(_engine.map_data.get("objective_type", "")) == "recover_cipher_and_extract":
		_obj_badges_vbox.add_child(GothicStyle.make_badge_label("CIPHER: %s" % ("OK" if _engine.relic_recovered else "PENDING"), GothicStyle.EMERALD_BRIGHT if _engine.relic_recovered else GothicStyle.GOLD, 10))
		_obj_badges_vbox.add_child(GothicStyle.make_badge_label("EXTRACT: %d/2" % _engine.extracted_heroes.size(), GothicStyle.ICE_CYAN_BRIGHT, 10))
	if not str(_engine.map_data.get("boss_kind", "")).is_empty():
		_obj_badges_vbox.add_child(GothicStyle.make_badge_label("BOSS: %s" % ("SLAIN" if _engine.boss_defeated else "ACTIVE"), GothicStyle.EMERALD_BRIGHT if _engine.boss_defeated else GothicStyle.CRIMSON, 10))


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
		card.custom_minimum_size = Vector2(178, 44)
		var bcol: Color = GothicStyle.ICE_CYAN_BRIGHT if is_sel else (Color(0.18, 0.56, 0.72) if alive else Color(0.38, 0.14, 0.14))
		var bgcol: Color = Color(0.05, 0.20, 0.28) if is_sel else GothicStyle.SLATE_DARK
		var csb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(bgcol, bcol, 0.88 if alive else 0.48, 6, 2 if is_sel else 1)
		csb.content_margin_left = 4
		csb.content_margin_right = 5
		csb.content_margin_top = 3
		csb.content_margin_bottom = 3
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
		row.add_theme_constant_override("separation", 6)
		row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		card.add_child(row)

		var tex: TextureRect = TextureRect.new()
		tex.custom_minimum_size = Vector2(46, 34)
		tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		tex.texture = GothicStyle.load_texture_safe(str(h.get("portrait", "")))
		tex.modulate = Color(1, 1, 1, 1) if alive else Color(0.45, 0.35, 0.35, 0.65)
		tex.mouse_filter = Control.MOUSE_FILTER_IGNORE
		row.add_child(tex)

		var mid: VBoxContainer = VBoxContainer.new()
		mid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		mid.alignment = BoxContainer.ALIGNMENT_CENTER
		mid.add_theme_constant_override("separation", 2)
		mid.mouse_filter = Control.MOUSE_FILTER_IGNORE
		row.add_child(mid)

		var top_r: HBoxContainer = HBoxContainer.new()
		top_r.add_theme_constant_override("separation", 3)
		top_r.mouse_filter = Control.MOUSE_FILTER_IGNORE
		mid.add_child(top_r)
		var hk: Label = Label.new()
		hk.text = "%d" % (i + 1)
		hk.add_theme_font_size_override("font_size", 9)
		hk.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
		top_r.add_child(hk)
		var short_name: String = str(h.get("name", ""))
		if " " in short_name:
			short_name = short_name.get_slice(" ", 1)
		var nl: Label = Label.new()
		nl.text = short_name.to_upper()
		nl.clip_text = true
		nl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		nl.add_theme_font_size_override("font_size", 9)
		nl.add_theme_color_override("font_color", Color(0.95, 0.99, 1.0) if is_sel else Color(0.78, 0.90, 0.96))
		top_r.add_child(nl)

		var hp: int = maxi(0, int(h.get("hp", 0)))
		var mhp: int = maxi(1, int(h.get("max_hp", 100)))
		var bar: ProgressBar = ProgressBar.new()
		bar.custom_minimum_size = Vector2(0, 5)
		bar.show_percentage = false
		bar.max_value = float(mhp)
		bar.value = float(hp)
		bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var bg_sb: StyleBoxFlat = StyleBoxFlat.new()
		bg_sb.bg_color = Color(0.05, 0.10, 0.13, 0.95)
		var fg_sb: StyleBoxFlat = StyleBoxFlat.new()
		fg_sb.bg_color = GothicStyle.ICE_CYAN_BRIGHT if hp > mhp * 0.35 else GothicStyle.CRIMSON
		bar.add_theme_stylebox_override("background", bg_sb)
		bar.add_theme_stylebox_override("fill", fg_sb)
		mid.add_child(bar)

		var hpl: Label = Label.new()
		hpl.text = "%d" % hp if (alive and not extracted) else ("KO" if not alive else "OUT")
		hpl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		hpl.add_theme_font_size_override("font_size", 9)
		hpl.add_theme_color_override("font_color", Color(0.84, 0.96, 1.0) if alive else GothicStyle.CRIMSON)
		mid.add_child(hpl)

		# Right circular AP badge
		if alive and not extracted:
			var ap: int = int(h.get("ap", 0))
			var ap_pill: PanelContainer = PanelContainer.new()
			ap_pill.custom_minimum_size = Vector2(26, 26)
			ap_pill.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			ap_pill.mouse_filter = Control.MOUSE_FILTER_IGNORE
			ap_pill.add_theme_stylebox_override("panel", GothicStyle.make_circle_badge_style(
				Color(0.06, 0.24, 0.36, 0.96) if ap > 0 else Color(0.08, 0.10, 0.12, 0.78),
				GothicStyle.ICE_CYAN_BRIGHT if ap > 0 else Color(0.32, 0.38, 0.42),
				2 if ap > 0 else 1
			))
			var ap_t: Label = Label.new()
			ap_t.text = str(ap)
			ap_t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			ap_t.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			ap_t.add_theme_font_override("font", GothicStyle.get_header_font())
			ap_t.add_theme_font_size_override("font_size", 11)
			ap_t.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT if ap >= 3 else (GothicStyle.ICE_CYAN_BRIGHT if ap > 0 else Color(0.45, 0.50, 0.54)))
			ap_pill.add_child(ap_t)
			row.add_child(ap_pill)


func _refresh_heroic_card() -> void:
	var hero: Dictionary = _engine.get_selected_hero()
	if hero.is_empty():
		return
	_hero_portrait_rect.texture = GothicStyle.load_texture_safe(str(hero.get("portrait", "")))
	_hero_name_lbl.text = str(hero.get("name", "")).to_upper()
	var wing: String = GothicStyle.get_wing_label(str(hero.get("wing", "")))
	var role: String = str(hero.get("role", "VANGUARD")).to_upper()
	_hero_class_lbl.text = "%s • %s" % [wing, role]
	_hero_hp_lbl.text = "%d/%d" % [int(hero.get("hp", 0)), int(hero.get("max_hp", 100))]
	_hero_cp_lbl.text = "%d" % int(hero.get("shield", 0))
	_hero_ap_lbl.text = "%d/%d" % [int(hero.get("ap", 0)), maxi(3, int(hero.get("max_ap", 3)))]
	_hero_wpn_lbl.text = "%d" % int(hero.get("base_damage", 20))


func _refresh_reserve_drawer() -> void:
	for c: Node in _reserve_vbox.get_children():
		c.queue_free()
	var count: int = _engine.reserve_squad.size()
	if count == 0:
		_reserve_popover.visible = false
		return
	_reserve_vbox.add_child(GothicStyle.make_section_title("RESERVE DROP PODS (2 CP)", 10, GothicStyle.ICE_CYAN_BRIGHT))
	for i: int in range(count):
		var r: Dictionary = _engine.reserve_squad[i]
		var btn: Button = Button.new()
		btn.text = "DROP: %s" % str(r.get("name", ""))
		btn.custom_minimum_size = Vector2(198, 30)
		var active_pick: bool = (_engine.action_mode == "deploy_reserve" and _engine.selected_reserve_index == i)
		var can_afford: bool = (_engine.command_points >= BattleEngine.RESERVE_DROP_CP_COST)
		btn.disabled = not can_afford
		GothicStyle.apply_button_theme(btn, active_pick or can_afford, false, 10)
		var r_idx: int = i
		btn.pressed.connect(func() -> void:
			GothicStyle.play_click_safe(self)
			_engine.select_reserve(r_idx)
			_reserve_open = false
			_reserve_popover.visible = false
		)
		_reserve_vbox.add_child(btn)


func _refresh_auspex_intel() -> void:
	for c: Node in _intel_vbox.get_children():
		c.queue_free()
	var hpos: Vector2i = _engine.hovered_tile
	if hpos.x >= 0 and hpos.y >= 0:
		var preview: Dictionary = _engine.preview_attack(hpos)
		if not preview.is_empty():
			_intel_vbox.add_child(GothicStyle.make_section_title("TARGET SOLUTION", 10, GothicStyle.ICE_CYAN_BRIGHT))
			var tgt: Label = Label.new()
			tgt.text = "%s • %s" % [str(preview.get("target_name", "")), str(preview.get("skill_name", ""))]
			tgt.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			tgt.add_theme_font_size_override("font_size", 10)
			tgt.add_theme_color_override("font_color", GothicStyle.IVORY)
			_intel_vbox.add_child(tgt)
			var dmg_lbl: Label = Label.new()
			dmg_lbl.text = "DMG %d-%d • 100%% HIT • CRIT %d%%" % [int(preview.get("min_dmg", 0)), int(preview.get("max_dmg", 0)), int(preview.get("crit_chance", 0))]
			dmg_lbl.add_theme_font_size_override("font_size", 10)
			dmg_lbl.add_theme_color_override("font_color", GothicStyle.AMBER)
			_intel_vbox.add_child(dmg_lbl)
			return
	var hero: Dictionary = _engine.get_selected_hero()
	if not hero.is_empty():
		var hp_pos: Vector2i = hero.get("pos", Vector2i.ZERO)
		var info_l: Label = Label.new()
		info_l.text = "Elevation: +%d  •  Enemies Alive: %d\nHover any enemy for damage preview." % [_engine.get_tile_elevation(hp_pos), _count_alive_enemies()]
		info_l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		info_l.add_theme_font_size_override("font_size", 10)
		info_l.add_theme_color_override("font_color", Color(0.76, 0.88, 0.94))
		_intel_vbox.add_child(info_l)


func _count_alive_enemies() -> int:
	var n: int = 0
	for e: Dictionary in _engine.enemies:
		if bool(e.get("alive", false)):
			n += 1
	return n


func _refresh_command_dock() -> void:
	var hero: Dictionary = _engine.get_selected_hero()
	for c: Node in _dock_actions_hbox.get_children():
		c.queue_free()
	if hero.is_empty():
		return

	var ap: int = int(hero.get("ap", 0))
	var can_act: bool = (_engine.phase == "squad" and _engine.mission_status == "active" and bool(hero.get("alive", false)) and ap > 0)
	var is_dash: bool = bool(hero.get("has_moved", false))
	var force_armed: bool = bool(hero.get("force_strike_armed", false))

	_update_dock_header_text()

	_add_icon_tile("M", "MOVE" if not is_dash else "DASH", "MOVE / DASH", _engine.action_mode == "move", can_act, GothicStyle.ICE_CYAN_BRIGHT, "Advance along the cyan contour. Costs 1 AP.", func() -> void:
		_engine.set_action_mode("move")
	, "1AP")
	_add_icon_tile("F", "FIRE", "SELECT TARGET", _engine.action_mode == "attack" and not force_armed, can_act, GothicStyle.AMBER, "100%% Hit weapon fire • DMG %d • RNG %d • +1 Stun." % [int(hero.get("base_damage", 20)), int(hero.get("weapon_range", 4))], func() -> void:
		_engine.set_action_mode("attack")
		if _engine.get_attackable_tiles().is_empty():
			show_action_toast("No target in weapon range or LOS — press [M] to move closer!", true, 2.6)
	, "1AP")
	var force_usable: bool = force_armed or (can_act and _engine.command_points >= BattleEngine.FORCE_STRIKE_CP_COST)
	_add_icon_tile("K", "FORCE", "FORCE STRIKE", force_armed, force_usable, Color(1.0, 0.90, 0.24), "1 CP • +12 DMG & +2 Stun on next basic shot!", func() -> void:
		_engine.toggle_force_strike()
	, "ON" if force_armed else "1CP")

	var skill_short_map: Dictionary = {
		"plasma_volley": "PLASMA",
		"lions_litany": "LITANY",
		"orbital_lance": "CANNON",
		"overcharge_blast": "BLAST",
		"thermal_vent": "VENT",
		"narthecium_mend": "MEND",
		"stimm_surge": "SURGE",
		"shadow_leap": "LEAP",
		"shroud_grenade": "SMOKE",
		"suppressing_barrage": "BARRAGE",
		"fortified_overwatch": "WATCH+",
		"mind_worm": "MIND",
		"aversion_hex": "HEX"
	}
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
		var sk_name: String = str(sk.get("name", "")).to_upper()
		var short_glyph: String = str(skill_short_map.get(sid, sk_name.left(6)))
		var tip_desc: String = "%d AP%s • %s" % [ap_cost, (" • %d CP" % cp_cost) if cp_cost > 0 else "", str(sk.get("description", ""))]
		var badge: String = ("CD%d" % cd) if cd > 0 else ("%dCP" % cp_cost)
		var is_sig: bool = (sid == "orbital_lance")
		var sk_accent: Color = Color(1.0, 0.78, 0.20) if is_sig else (sk.get("color", GothicStyle.GOLD) as Color)
		_add_icon_tile(str(sk.get("hotkey", "")), short_glyph, sk_name, active, usable, sk_accent, tip_desc, func() -> void:
			_engine.select_skill(sid)
		, badge, is_sig)

	var aegis_cd: int = int(hero.get("aegis_cd", 0))
	var aegis_cost: int = _engine.get_aegis_cp_cost()
	var aegis_gain: int = BattleEngine.AEGIS_SHIELD_DEATHWING if str(hero.get("wing", "")) == "deathwing" else BattleEngine.AEGIS_SHIELD_BASE
	var aegis_usable: bool = can_act and aegis_cd <= 0 and _engine.command_points >= aegis_cost
	var aegis_tag: String = ("CD%d" % aegis_cd) if aegis_cd > 0 else ("0CP" if aegis_cost == 0 else ("%dCP" % aegis_cost))
	_add_icon_tile("T", "SHIELD", "AEGIS SHIELD", false, aegis_usable, GothicStyle.ICE_CYAN_BRIGHT, "1 AP, %s • Gain +%d Shield immediately." % [aegis_tag, aegis_gain], func() -> void:
		_engine.use_aegis_shield()
	, aegis_tag)

	_add_icon_tile("O", "WATCH", "OVERWATCH", _engine.action_mode == "overwatch", can_act, GothicStyle.GOLD, "Reaction fire +15 Shield when enemies advance.", func() -> void:
		_engine.set_action_mode("overwatch")
	, "1AP")
	_add_icon_tile("B", "MELTA", "MELTA BOMB", _engine.action_mode == "plant_bomb", can_act, Color(1.0, 0.45, 0.16), "1 AP • Plant bomb (RNG 2, 120 DMG next turn vs Bases).", func() -> void:
		_engine.set_action_mode("plant_bomb")
	, "1AP")
	var beacon_ready: bool = (_engine.phase == "squad" and _engine.mission_status == "active" and bool(hero.get("alive", false)) and not bool(_engine._beacon_deployed_this_turn))
	_add_icon_tile("V", "BEACON", "DROP BEACON", _engine.action_mode == "deploy_beacon", beacon_ready, GothicStyle.ICE_CYAN_BRIGHT, "0 AP (Free 1/turn) • Orbital Drop Beacon (RNG 6).", func() -> void:
		_engine.set_action_mode("deploy_beacon")
	, "FREE")

	var stim_cd: int = int(hero.get("med_stim_cd", 0))
	var stim_usable: bool = can_act and stim_cd <= 0 and _engine.command_points >= BattleEngine.MED_STIM_CP_COST
	var stim_tag: String = ("CD%d" % stim_cd) if stim_cd > 0 else "1CP"
	_add_icon_tile("G", "STIM", "FIELD MED-STIM", false, stim_usable, Color(0.28, 0.96, 0.58), "1 AP, 1 CP • +35 HP, +15 Shield & Cleanse.", func() -> void:
		var h_now: Dictionary = _engine.get_selected_hero()
		var now_s: float = float(Time.get_ticks_msec()) / 1000.0
		if not h_now.is_empty() and int(h_now.get("hp", 0)) >= int(h_now.get("max_hp", 1)) and now_s > _stim_confirm_until:
			_stim_confirm_until = now_s + 3.5
			show_action_toast("Already at Full HP! Click STIM [G] again for +15 Shield only.", true, 3.0)
			return
		_stim_confirm_until = 0.0
		_engine.use_med_stim()
	, stim_tag)

	_add_icon_tile("U", "UNDO", "UNDO MOVE", false, _engine.can_undo_move(), Color(0.56, 0.88, 1.0), "Revert last move and refund AP.", func() -> void:
		_engine.undo_last_move()
	, "FREE")


func _update_dock_header_text() -> void:
	if not _hovered_action_title.is_empty():
		_dock_mode_lbl.text = _hovered_action_title
		_dock_desc_lbl.text = _hovered_action_desc
		return
	var hero: Dictionary = _engine.get_selected_hero()
	match _engine.action_mode:
		"skill":
			var sk: Dictionary = _engine.get_selected_skill()
			_dock_mode_lbl.text = str(sk.get("name", "SKILL")).to_upper()
			_dock_desc_lbl.text = str(sk.get("description", "Select valid target tile."))
		"plant_bomb":
			_dock_mode_lbl.text = "PLANT MELTA BOMB"
			_dock_desc_lbl.text = "Select an adjacent tile or Base within range 2 (120 DMG)."
		"deploy_beacon":
			_dock_mode_lbl.text = "DEPLOY DROP BEACON"
			_dock_desc_lbl.text = "FREE (0 AP) • Place reinforcement beacon within range 6."
		"deploy_reserve":
			_dock_mode_lbl.text = "DROP POD TARGET"
			_dock_desc_lbl.text = "Click a glowing cyan drop zone tile (2 CP)."
		"attack":
			if not hero.is_empty() and bool(hero.get("force_strike_armed", false)):
				_dock_mode_lbl.text = "FORCE STRIKE ARMED"
				_dock_desc_lbl.text = "Next basic attack deals +12 DMG & +2 Stun (100% HIT)."
			elif _engine.get_attackable_tiles().is_empty():
				_dock_mode_lbl.text = "NO TARGET IN RANGE"
				_dock_desc_lbl.text = "Advance closer or clear Line of Sight ([M] to Move)."
			else:
				_dock_mode_lbl.text = "SELECT TARGET"
				_dock_desc_lbl.text = "Click any crimson-framed enemy or Base (100% HIT)."
		_:
			if not hero.is_empty() and bool(hero.get("force_strike_armed", false)):
				_dock_mode_lbl.text = "FORCE STRIKE ARMED"
				_dock_desc_lbl.text = "Next basic attack deals +12 DMG & +2 Stun (100% HIT)."
			else:
				_dock_mode_lbl.text = "MOVE / SELECT TARGET"
				_dock_desc_lbl.text = "Click inside cyan border to move, enemy to strike, or [R] CANNON."


func _add_icon_tile(
	hotkey: String,
	glyph_txt: String,
	full_title: String,
	is_active: bool,
	is_enabled: bool,
	accent: Color,
	desc: String,
	cb: Callable,
	badge_txt: String = "",
	is_signature: bool = false
) -> void:
	var btn: Button = Button.new()
	btn.custom_minimum_size = Vector2(58 if is_signature else 53, 52)
	btn.tooltip_text = "%s [%s]\n%s" % [full_title, hotkey, desc]
	btn.disabled = not is_enabled
	btn.text = "%s\n[%s]%s" % [glyph_txt, hotkey, (" " + badge_txt) if not badge_txt.is_empty() else ""]
	btn.add_theme_font_override("font", GothicStyle.get_header_font())
	btn.add_theme_font_size_override("font_size", 8)

	var ns: StyleBoxFlat = StyleBoxFlat.new()
	if is_signature and is_enabled:
		ns.bg_color = Color(0.24, 0.14, 0.03, 0.96) if not is_active else Color(0.36, 0.22, 0.04, 0.98)
		ns.border_color = Color(1.0, 0.84, 0.26)
		ns.set_border_width_all(2)
		ns.shadow_color = Color(1.0, 0.62, 0.14, 0.45)
		ns.shadow_size = 6
	else:
		ns.bg_color = Color(0.05, 0.22, 0.34, 0.96) if is_active else (Color(0.04, 0.10, 0.14, 0.90) if is_enabled else Color(0.04, 0.06, 0.08, 0.50))
		ns.border_color = accent.lightened(0.25) if is_active else (Color(accent.r, accent.g, accent.b, 0.65) if is_enabled else Color(0.22, 0.28, 0.32, 0.45))
		ns.set_border_width_all(2 if is_active else 1)
		if is_active:
			ns.shadow_color = Color(accent.r, accent.g, accent.b, 0.45)
			ns.shadow_size = 5
	ns.set_corner_radius_all(3)
	ns.content_margin_left = 1
	ns.content_margin_right = 1
	var hs: StyleBoxFlat = ns.duplicate() as StyleBoxFlat
	hs.bg_color = Color(0.08, 0.28, 0.42, 0.98)
	hs.border_color = accent.lightened(0.35)
	hs.set_border_width_all(2)
	btn.add_theme_stylebox_override("normal", ns)
	btn.add_theme_stylebox_override("hover", hs)
	btn.add_theme_stylebox_override("pressed", hs)
	btn.add_theme_stylebox_override("disabled", ns)
	btn.add_theme_color_override("font_color", Color(0.96, 1.0, 1.0) if is_active else (accent.lightened(0.25) if is_enabled else Color(0.40, 0.46, 0.50, 0.6)))
	btn.add_theme_color_override("font_hover_color", Color(1.0, 1.0, 1.0))
	btn.add_theme_color_override("font_disabled_color", Color(0.40, 0.46, 0.50, 0.6))
	btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if is_enabled else Control.CURSOR_ARROW

	btn.mouse_entered.connect(func() -> void:
		_hovered_action_title = "%s [%s]" % [full_title, hotkey]
		_hovered_action_desc = desc
		_update_dock_header_text()
	)
	btn.mouse_exited.connect(func() -> void:
		_hovered_action_title = ""
		_hovered_action_desc = ""
		_update_dock_header_text()
	)
	btn.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		cb.call()
	)
	_dock_actions_hbox.add_child(btn)


# ---------- Zone 7 Refresh: Enemy Roster Rail ----------
func _refresh_enemy_roster() -> void:
	for c: Node in _enemy_list_vbox.get_children():
		c.queue_free()

	var alive_list: Array[Dictionary] = []
	var boss_unit: Dictionary = {}
	for e: Dictionary in _engine.enemies:
		if not bool(e.get("alive", false)):
			continue
		if bool(e.get("is_boss", false)):
			boss_unit = e
		alive_list.append(e)

	var struct_list: Array[Dictionary] = []
	for obj: Dictionary in _engine.objectives:
		if bool(obj.get("completed", false)):
			continue
		var ot: String = str(obj.get("type", ""))
		if ot == "base" or ot == "destroy_structure":
			struct_list.append(obj)

	var attackable_set: Dictionary = {}
	if _engine.phase == "squad" and _engine.mission_status == "active":
		for ap_t: Vector2i in _engine.get_attackable_tiles():
			attackable_set[ap_t] = true

	if not boss_unit.is_empty():
		_enemy_boss_name_lbl.text = str(boss_unit.get("name", "BOSS")).to_upper()
		_enemy_boss_meta_lbl.text = "HP %d/%d  •  %d FOES" % [int(boss_unit.get("hp", 0)), int(boss_unit.get("max_hp", 1)), alive_list.size()]
		_enemy_boss_name_lbl.add_theme_color_override("font_color", GothicStyle.TOXIC_GREEN.lightened(0.25))
	elif not alive_list.is_empty():
		_enemy_boss_name_lbl.text = "HOSTILE FORCES"
		if not struct_list.is_empty():
			_enemy_boss_meta_lbl.text = "%d FOES • %d BASES" % [alive_list.size(), struct_list.size()]
		else:
			_enemy_boss_meta_lbl.text = "%d ACTIVE TARGETS" % alive_list.size()
		_enemy_boss_name_lbl.add_theme_color_override("font_color", GothicStyle.TOXIC_GREEN.lightened(0.25))
	elif not struct_list.is_empty():
		_enemy_boss_name_lbl.text = "OBJECTIVE TARGETS"
		_enemy_boss_meta_lbl.text = "%d STRUCTURES LEFT" % struct_list.size()
		_enemy_boss_name_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	elif str(_engine.map_data.get("objective_type", "")) == "recover_cipher_and_extract" and _engine.mission_status == "active":
		_enemy_boss_name_lbl.text = "OBJECTIVE TARGETS"
		_enemy_boss_meta_lbl.text = "EXTRACT %d/2" % mini(2, _engine.extracted_heroes.size()) if _engine.relic_recovered else "CIPHER PENDING"
		_enemy_boss_name_lbl.add_theme_color_override("font_color", GothicStyle.EMERALD_BRIGHT if _engine.relic_recovered else GothicStyle.GOLD_BRIGHT)
	else:
		_enemy_boss_name_lbl.text = "HOSTILE FORCES"
		_enemy_boss_meta_lbl.text = "SECTOR CLEAR"
		_enemy_boss_name_lbl.add_theme_color_override("font_color", GothicStyle.EMERALD_BRIGHT)

	# Sort: boss first, then lowest HP so focus targets sit prominently
	alive_list.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		var ab: bool = bool(a.get("is_boss", false))
		var bb: bool = bool(b.get("is_boss", false))
		if ab != bb:
			return ab
		return int(a.get("hp", 999)) < int(b.get("hp", 999))
	)

	var shown_count: int = 0
	var max_total: int = 12
	var max_show_enemies: int = mini(max_total, alive_list.size())
	for idx: int in range(max_show_enemies):
		shown_count += 1
		var e: Dictionary = alive_list[idx]
		var is_boss: bool = bool(e.get("is_boss", false))
		var is_exec: bool = _engine.is_enemy_executable(e)
		var border_col: Color = GothicStyle.GOLD_BRIGHT if is_exec else (GothicStyle.CRIMSON if is_boss else GothicStyle.TOXIC_GREEN)

		var card: PanelContainer = PanelContainer.new()
		card.custom_minimum_size = Vector2(174, 38)
		var csb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(Color(0.06, 0.11, 0.04), border_col, 0.88, 6, 2 if (is_boss or is_exec) else 1)
		csb.content_margin_left = 6
		csb.content_margin_right = 6
		csb.content_margin_top = 3
		csb.content_margin_bottom = 3
		card.add_theme_stylebox_override("panel", csb)
		card.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		var epos: Vector2i = e.get("pos", Vector2i.ZERO) as Vector2i
		card.gui_input.connect(func(ev: InputEvent) -> void:
			if ev is InputEventMouseButton and (ev as InputEventMouseButton).pressed and (ev as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
				GothicStyle.play_click_safe(self)
				if _camera_rig != null and _camera_rig.has_method("focus_world"):
					var wp: Vector3 = GameData.grid_to_world(epos, _engine.get_tile_elevation(epos))
					_camera_rig.call("focus_world", wp)
		)
		_enemy_list_vbox.add_child(card)

		var row: HBoxContainer = HBoxContainer.new()
		row.add_theme_constant_override("separation", 5)
		row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		card.add_child(row)

		# Red circular armor badge
		var arm_val: int = int(e.get("armor", 0))
		var arm_pill: PanelContainer = PanelContainer.new()
		arm_pill.custom_minimum_size = Vector2(20, 20)
		arm_pill.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		arm_pill.mouse_filter = Control.MOUSE_FILTER_IGNORE
		arm_pill.add_theme_stylebox_override("panel", GothicStyle.make_circle_badge_style(Color(0.45, 0.08, 0.08, 0.95), Color(1.0, 0.34, 0.28), 1))
		var arm_lbl: Label = Label.new()
		arm_lbl.text = str(arm_val)
		arm_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		arm_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		arm_lbl.add_theme_font_size_override("font_size", 9)
		arm_lbl.add_theme_color_override("font_color", Color(1.0, 0.94, 0.90))
		arm_pill.add_child(arm_lbl)
		row.add_child(arm_pill)

		var info: VBoxContainer = VBoxContainer.new()
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		info.alignment = BoxContainer.ALIGNMENT_CENTER
		info.add_theme_constant_override("separation", 2)
		info.mouse_filter = Control.MOUSE_FILTER_IGNORE
		row.add_child(info)

		var nm_lbl: Label = Label.new()
		nm_lbl.text = ("EXEC! " if is_exec else "") + str(e.get("name", "FOE")).to_upper()
		nm_lbl.clip_text = true
		nm_lbl.add_theme_font_size_override("font_size", 8)
		nm_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT if is_exec else Color(0.92, 0.98, 0.80))
		info.add_child(nm_lbl)

		var hp: int = maxi(0, int(e.get("hp", 0)))
		var mhp: int = maxi(1, int(e.get("max_hp", 1)))
		var bar: ProgressBar = ProgressBar.new()
		bar.custom_minimum_size = Vector2(0, 5)
		bar.show_percentage = false
		bar.max_value = float(mhp)
		bar.value = float(hp)
		bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var bg_sb: StyleBoxFlat = StyleBoxFlat.new()
		bg_sb.bg_color = Color(0.10, 0.14, 0.06, 0.95)
		var fg_sb: StyleBoxFlat = StyleBoxFlat.new()
		fg_sb.bg_color = Color(1.0, 0.30, 0.22) if is_boss else GothicStyle.TOXIC_GREEN
		bar.add_theme_stylebox_override("background", bg_sb)
		bar.add_theme_stylebox_override("fill", fg_sb)
		info.add_child(bar)

		var hp_num: Label = Label.new()
		hp_num.text = str(hp)
		hp_num.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		hp_num.add_theme_font_size_override("font_size", 10)
		hp_num.add_theme_color_override("font_color", Color(0.92, 0.98, 0.82))
		row.add_child(hp_num)

	# Remaining destroyable structure cards (Ork Bases / Relays / Beacons)
	for s_obj: Dictionary in struct_list:
		if shown_count >= max_total:
			break
		shown_count += 1
		var spos: Vector2i = s_obj.get("pos", Vector2i.ZERO) as Vector2i
		var s_in_range: bool = attackable_set.has(spos)
		var s_border: Color = GothicStyle.AMBER if s_in_range else Color(0.85, 0.36, 0.22)
		var s_card: PanelContainer = PanelContainer.new()
		s_card.custom_minimum_size = Vector2(174, 38)
		var sc_sb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(Color(0.14, 0.06, 0.03), s_border, 0.92, 6, 2 if s_in_range else 1)
		sc_sb.content_margin_left = 6
		sc_sb.content_margin_right = 6
		sc_sb.content_margin_top = 3
		sc_sb.content_margin_bottom = 3
		s_card.add_theme_stylebox_override("panel", sc_sb)
		s_card.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		s_card.tooltip_text = "Click to focus%s" % (" & FIRE!" if (s_in_range and _engine.action_mode == "attack") else " structure")
		s_card.gui_input.connect(func(ev: InputEvent) -> void:
			if ev is InputEventMouseButton and (ev as InputEventMouseButton).pressed and (ev as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
				GothicStyle.play_click_safe(self)
				if _camera_rig != null and _camera_rig.has_method("focus_world"):
					var wp_s: Vector3 = GameData.grid_to_world(spos, _engine.get_tile_elevation(spos))
					_camera_rig.call("focus_world", wp_s)
				if _engine.phase == "squad" and _engine.mission_status == "active" and _engine.get_attackable_tiles().has(spos):
					if _engine.action_mode == "attack":
						_engine.handle_tile_tap(spos)
					elif _engine.action_mode == "move":
						_engine.set_hovered_tile(spos)
		)
		_enemy_list_vbox.add_child(s_card)

		var s_row: HBoxContainer = HBoxContainer.new()
		s_row.add_theme_constant_override("separation", 5)
		s_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		s_card.add_child(s_row)

		var b_pill: PanelContainer = PanelContainer.new()
		b_pill.custom_minimum_size = Vector2(20, 20)
		b_pill.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		b_pill.mouse_filter = Control.MOUSE_FILTER_IGNORE
		b_pill.add_theme_stylebox_override("panel", GothicStyle.make_circle_badge_style(Color(0.38, 0.14, 0.04, 0.96), s_border, 1))
		var b_lbl: Label = Label.new()
		b_lbl.text = "B"
		b_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		b_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		b_lbl.add_theme_font_size_override("font_size", 9)
		b_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT if s_in_range else Color(1.0, 0.84, 0.68))
		b_pill.add_child(b_lbl)
		s_row.add_child(b_pill)

		var s_info: VBoxContainer = VBoxContainer.new()
		s_info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		s_info.alignment = BoxContainer.ALIGNMENT_CENTER
		s_info.add_theme_constant_override("separation", 2)
		s_info.mouse_filter = Control.MOUSE_FILTER_IGNORE
		s_row.add_child(s_info)

		var s_title: String = str(s_obj.get("label", "ORK BASE" if str(s_obj.get("type", "")) == "base" else "RELAY")).to_upper()
		if s_title.contains("BEACON"):
			s_title = "BEACON"
		var sn_lbl: Label = Label.new()
		sn_lbl.text = ("FIRE! " if s_in_range else "") + s_title
		sn_lbl.clip_text = true
		sn_lbl.add_theme_font_size_override("font_size", 8)
		sn_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT if s_in_range else Color(1.0, 0.80, 0.62))
		s_info.add_child(sn_lbl)

		var s_hp: int = maxi(0, int(s_obj.get("hp", 0)))
		var s_mhp: int = maxi(1, int(s_obj.get("max_hp", BattleEngine.BASE_HP_MAX)))
		var s_bar: ProgressBar = ProgressBar.new()
		s_bar.custom_minimum_size = Vector2(0, 5)
		s_bar.show_percentage = false
		s_bar.max_value = float(s_mhp)
		s_bar.value = float(s_hp)
		s_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var sbg: StyleBoxFlat = StyleBoxFlat.new()
		sbg.bg_color = Color(0.16, 0.08, 0.04, 0.95)
		var sfg: StyleBoxFlat = StyleBoxFlat.new()
		sfg.bg_color = GothicStyle.AMBER if s_in_range else Color(0.95, 0.44, 0.20)
		s_bar.add_theme_stylebox_override("background", sbg)
		s_bar.add_theme_stylebox_override("fill", sfg)
		s_info.add_child(s_bar)

		var s_hp_lbl: Label = Label.new()
		s_hp_lbl.text = "%d/%d" % [s_hp, s_mhp]
		s_hp_lbl.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		s_hp_lbl.add_theme_font_size_override("font_size", 9)
		s_hp_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT if s_in_range else Color(1.0, 0.84, 0.68))
		s_row.add_child(s_hp_lbl)

	# Op III clickable objective card when all enemies are cleared
	if alive_list.is_empty() and str(_engine.map_data.get("objective_type", "")) == "recover_cipher_and_extract" and _engine.mission_status == "active":
		var dir_op3: Dictionary = _engine.get_remaining_objective_directive()
		var op3_pos: Vector2i = dir_op3.get("focus_pos", Vector2i(-1, -1)) as Vector2i
		var op3_col: Color = GothicStyle.EMERALD_BRIGHT if _engine.relic_recovered else GothicStyle.GOLD_BRIGHT
		var op3_bg: Color = Color(0.04, 0.14, 0.08) if _engine.relic_recovered else Color(0.14, 0.10, 0.03)
		var op3_card: PanelContainer = PanelContainer.new()
		op3_card.custom_minimum_size = Vector2(174, 42)
		var op3_sb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(op3_bg, op3_col, 0.94, 6, 2)
		op3_sb.content_margin_left = 7
		op3_sb.content_margin_right = 7
		op3_sb.content_margin_top = 4
		op3_sb.content_margin_bottom = 4
		op3_card.add_theme_stylebox_override("panel", op3_sb)
		op3_card.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		op3_card.tooltip_text = "Click to pan camera to objective"
		op3_card.gui_input.connect(func(ev: InputEvent) -> void:
			if ev is InputEventMouseButton and (ev as InputEventMouseButton).pressed and (ev as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
				GothicStyle.play_click_safe(self)
				if _camera_rig != null and _camera_rig.has_method("focus_world") and TacticalPathfinder.is_inside(op3_pos):
					var wp_o: Vector3 = GameData.grid_to_world(op3_pos, _engine.get_tile_elevation(op3_pos))
					_camera_rig.call("focus_world", wp_o, 20.0)
		)
		_enemy_list_vbox.add_child(op3_card)

		var o_row: HBoxContainer = HBoxContainer.new()
		o_row.add_theme_constant_override("separation", 6)
		o_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		op3_card.add_child(o_row)

		var o_pill: PanelContainer = PanelContainer.new()
		o_pill.custom_minimum_size = Vector2(20, 20)
		o_pill.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		o_pill.mouse_filter = Control.MOUSE_FILTER_IGNORE
		o_pill.add_theme_stylebox_override("panel", GothicStyle.make_circle_badge_style(op3_bg.lightened(0.08), op3_col, 1))
		var o_ico: Label = Label.new()
		o_ico.text = "X" if _engine.relic_recovered else "O"
		o_ico.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		o_ico.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		o_ico.add_theme_font_size_override("font_size", 9)
		o_ico.add_theme_color_override("font_color", op3_col)
		o_pill.add_child(o_ico)
		o_row.add_child(o_pill)

		var o_lbl: Label = Label.new()
		o_lbl.text = "EXTRACTION PAD (%d/2)" % mini(2, _engine.extracted_heroes.size()) if _engine.relic_recovered else "RECOVER FALLEN CIPHER"
		o_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		o_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		o_lbl.add_theme_font_size_override("font_size", 8)
		o_lbl.add_theme_color_override("font_color", op3_col)
		o_row.add_child(o_lbl)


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


func _on_tutorial_unit_moved(_uid: String, _path: Array, is_hero: bool) -> void:
	if is_hero and _tutorial_coach != null:
		_tutorial_coach.notify_event("moved")


func _on_tutorial_vfx(event: Dictionary) -> void:
	if _tutorial_coach == null:
		return
	var t: String = str(event.get("type", ""))
	if t in ["bolter_shot", "melee_slash"]:
		_tutorial_coach.notify_event("attacked")
	elif t in ["plasma_bolt", "plasma_explosion", "orbital_lance", "aura_pulse", "heal_beam", "psychic_beam", "psychic_pulse", "thermal_vent", "shadow_leap", "bolter_barrage"]:
		_tutorial_coach.notify_event("skill")


func _on_end_turn_pressed() -> void:
	if _engine == null or _engine.phase != "squad" or _engine.mission_status != "active":
		return
	if _tutorial_coach != null:
		_tutorial_coach.notify_event("end_turn")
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
	var wp: Vector3 = GameData.grid_to_world(p, elev)
	if _camera_rig.has_method("focus_world"):
		_camera_rig.call("focus_world", wp)


func _go_scene(path: String, title: String, hold: bool = false) -> void:
	if has_node("/root/SceneTransition"):
		get_node("/root/SceneTransition").call("transition_to_scene", path, title, hold)
	else:
		get_tree().change_scene_to_file(path)


func _on_next_operation() -> void:
	if has_node("/root/CampaignManager") and _engine != null:
		var cm: Node = get_node("/root/CampaignManager")
		cm.set("pending_mission_index", clampi(_engine.mission_index + 1, 0, 3))
	_go_scene("res://scenes/war_room.tscn", "ADVANCING TO WAR ROOM...")


func _on_retry_operation() -> void:
	_go_scene("res://scenes/battlefield.tscn", "REDEPLOYING DROP PODS...", true)
