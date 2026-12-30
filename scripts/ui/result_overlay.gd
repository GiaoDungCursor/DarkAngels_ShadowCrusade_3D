class_name ResultOverlay
extends CanvasLayer

signal next_operation_requested
signal retry_requested
signal war_room_requested
signal main_menu_requested

var _title_lbl: Label
var _subtitle_lbl: Label
var _stars_lbl: Label
var _debrief_panel: PanelContainer
var _debrief_speaker_lbl: Label
var _debrief_quote_lbl: Label
var _debrief_hook_lbl: Label
var _stats_grid: GridContainer
var _xp_hbox: HBoxContainer
var _next_btn: Button
var _retry_btn: Button
var _wr_btn: Button
var _mm_btn: Button
var _frame: PanelContainer
var _backdrop: ColorRect
var _action_locked: bool = false


func _init() -> void:
	layer = 60
	visible = false


func _ready() -> void:
	_build_ui()


func _build_ui() -> void:
	_backdrop = ColorRect.new()
	_backdrop.set_anchors_preset(Control.PRESET_FULL_RECT)
	_backdrop.color = Color(0.01, 0.02, 0.03, 0.80)
	add_child(_backdrop)

	var center: CenterContainer = CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(center)

	_frame = PanelContainer.new()
	_frame.custom_minimum_size = Vector2(720, 0)
	_frame.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, GothicStyle.ICE_CYAN_BRIGHT, 0.96, 12, 2))
	center.add_child(_frame)

	var root: VBoxContainer = VBoxContainer.new()
	root.add_theme_constant_override("separation", 14)
	_frame.add_child(root)

	_subtitle_lbl = Label.new()
	_subtitle_lbl.text = "AFTER-ACTION REPORT"
	_subtitle_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_subtitle_lbl.add_theme_font_size_override("font_size", 12)
	_subtitle_lbl.add_theme_color_override("font_color", GothicStyle.GOLD)
	root.add_child(_subtitle_lbl)

	_title_lbl = Label.new()
	_title_lbl.text = "VICTORY"
	_title_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_title_lbl.add_theme_font_size_override("font_size", 38)
	_title_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	_title_lbl.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	_title_lbl.add_theme_constant_override("shadow_offset_y", 2)
	root.add_child(_title_lbl)

	_stars_lbl = Label.new()
	_stars_lbl.text = "3 / 3 STARS"
	_stars_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_stars_lbl.add_theme_font_size_override("font_size", 28)
	_stars_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	root.add_child(_stars_lbl)

	root.add_child(GothicStyle.make_divider(GothicStyle.GOLD_DARK, 1))

	_debrief_panel = PanelContainer.new()
	var dsb: StyleBoxFlat = GothicStyle.make_panel_style(0.88, GothicStyle.GOLD_DARK, 1, 6, Color(0.04, 0.06, 0.08))
	dsb.content_margin_left = 14
	dsb.content_margin_right = 14
	dsb.content_margin_top = 8
	dsb.content_margin_bottom = 8
	_debrief_panel.add_theme_stylebox_override("panel", dsb)
	root.add_child(_debrief_panel)

	var dv: VBoxContainer = VBoxContainer.new()
	dv.add_theme_constant_override("separation", 3)
	_debrief_panel.add_child(dv)

	_debrief_speaker_lbl = Label.new()
	_debrief_speaker_lbl.add_theme_font_override("font", GothicStyle.get_header_font())
	_debrief_speaker_lbl.add_theme_font_size_override("font_size", 10)
	_debrief_speaker_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	dv.add_child(_debrief_speaker_lbl)

	_debrief_quote_lbl = Label.new()
	_debrief_quote_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_debrief_quote_lbl.add_theme_font_size_override("font_size", 13)
	_debrief_quote_lbl.add_theme_color_override("font_color", GothicStyle.IVORY)
	dv.add_child(_debrief_quote_lbl)

	_debrief_hook_lbl = Label.new()
	_debrief_hook_lbl.add_theme_font_size_override("font_size", 10)
	_debrief_hook_lbl.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
	dv.add_child(_debrief_hook_lbl)

	_stats_grid = GridContainer.new()
	_stats_grid.columns = 5
	_stats_grid.add_theme_constant_override("h_separation", 10)
	_stats_grid.add_theme_constant_override("v_separation", 8)
	root.add_child(_stats_grid)

	root.add_child(GothicStyle.make_section_title("SQUAD EXPERIENCE AWARDS", 12, GothicStyle.GOLD))
	_xp_hbox = HBoxContainer.new()
	_xp_hbox.add_theme_constant_override("separation", 10)
	_xp_hbox.alignment = BoxContainer.ALIGNMENT_CENTER
	root.add_child(_xp_hbox)

	root.add_child(GothicStyle.make_divider(GothicStyle.GOLD_DARK, 1))

	var btn_row: HBoxContainer = HBoxContainer.new()
	btn_row.add_theme_constant_override("separation", 10)
	btn_row.alignment = BoxContainer.ALIGNMENT_CENTER
	root.add_child(btn_row)

	_next_btn = Button.new()
	_next_btn.text = "NEXT OPERATION"
	_next_btn.custom_minimum_size = Vector2(165, 42)
	GothicStyle.apply_button_theme(_next_btn, true, false, 13)
	_next_btn.pressed.connect(func() -> void:
		if _action_locked:
			return
		_lock_buttons()
		GothicStyle.play_click_safe(self)
		next_operation_requested.emit()
	)
	btn_row.add_child(_next_btn)

	_retry_btn = Button.new()
	_retry_btn.text = "RETRY OPERATION"
	_retry_btn.custom_minimum_size = Vector2(155, 42)
	GothicStyle.apply_button_theme(_retry_btn, false, false, 13)
	_retry_btn.pressed.connect(func() -> void:
		if _action_locked:
			return
		_lock_buttons()
		GothicStyle.play_click_safe(self)
		retry_requested.emit()
	)
	btn_row.add_child(_retry_btn)

	_wr_btn = Button.new()
	_wr_btn.text = "WAR ROOM"
	_wr_btn.custom_minimum_size = Vector2(135, 42)
	GothicStyle.apply_button_theme(_wr_btn, false, false, 13)
	_wr_btn.pressed.connect(func() -> void:
		if _action_locked:
			return
		_lock_buttons()
		GothicStyle.play_click_safe(self)
		war_room_requested.emit()
	)
	btn_row.add_child(_wr_btn)

	_mm_btn = Button.new()
	_mm_btn.text = "MAIN MENU"
	_mm_btn.custom_minimum_size = Vector2(135, 42)
	GothicStyle.apply_button_theme(_mm_btn, false, true, 13)
	_mm_btn.pressed.connect(func() -> void:
		if _action_locked:
			return
		_lock_buttons()
		GothicStyle.play_click_safe(self)
		main_menu_requested.emit()
	)
	btn_row.add_child(_mm_btn)


func _lock_buttons() -> void:
	_action_locked = true
	for b: Button in [_next_btn, _retry_btn, _wr_btn, _mm_btn]:
		if b != null:
			b.disabled = true


func show_result(victory: bool, summary: Dictionary) -> void:
	_action_locked = false
	for b: Button in [_next_btn, _retry_btn, _wr_btn, _mm_btn]:
		if b != null:
			b.disabled = false

	var border_col: Color = GothicStyle.GOLD_BRIGHT if victory else GothicStyle.CRIMSON
	_frame.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, border_col, 0.96, 12, 2))

	_subtitle_lbl.text = "AFTER-ACTION REPORT • %s" % str(summary.get("mission_title", "")).to_upper()
	_title_lbl.text = "FOR THE LION — VICTORY" if victory else "SQUAD OVERWHELMED"
	_title_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT if victory else GothicStyle.CRIMSON.lightened(0.2))

	var stars: int = clampi(int(summary.get("earned_stars", 0)), 0, 3)
	_stars_lbl.text = "%d / 3 STARS" % stars
	_stars_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT if victory else GothicStyle.MUTED)

	for c: Node in _stats_grid.get_children():
		c.queue_free()

	_add_stat_box("TURNS", str(int(summary.get("turns", 0))), GothicStyle.IVORY)
	_add_stat_box("PURGED", str(int(summary.get("enemies_killed", 0))), GothicStyle.AMBER)
	_add_stat_box("DAMAGE", str(int(summary.get("total_damage", 0))), GothicStyle.CRIMSON.lightened(0.25))
	_add_stat_box("SURVIVED", "%d / %d" % [int(summary.get("heroes_alive", 0)), int(summary.get("heroes_total", 4))], GothicStyle.EMERALD_BRIGHT.lightened(0.25))
	_add_stat_box("REQUISITION", "+%d RP" % int(summary.get("earned_rp", 0)), GothicStyle.GOLD_BRIGHT)

	for c: Node in _xp_hbox.get_children():
		c.queue_free()

	var gd: Node = get_node("/root/GameData") if is_inside_tree() and has_node("/root/GameData") else null
	var xp_awards: Dictionary = summary.get("xp_awards", {}) as Dictionary if summary.get("xp_awards") is Dictionary else {}
	for hid_var: Variant in xp_awards.keys():
		var hid: String = str(hid_var)
		var xp_gain: int = int(xp_awards[hid_var])
		var h_info: Dictionary = gd.call("get_hero", hid) if gd != null else {}
		var card: PanelContainer = PanelContainer.new()
		card.custom_minimum_size = Vector2(142, 0)
		card.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.88, GothicStyle.GOLD_DARK, 1, 4, Color(0.06, 0.08, 0.09)))
		_xp_hbox.add_child(card)
		var v: VBoxContainer = VBoxContainer.new()
		v.add_theme_constant_override("separation", 4)
		card.add_child(v)
		var tex: TextureRect = TextureRect.new()
		tex.custom_minimum_size = Vector2(0, 74)
		tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		tex.texture = GothicStyle.load_texture_safe(str(h_info.get("portrait", "")))
		v.add_child(tex)
		var nl: Label = Label.new()
		nl.text = str(h_info.get("name", hid))
		nl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		nl.clip_text = true
		nl.add_theme_font_size_override("font_size", 11)
		nl.add_theme_color_override("font_color", GothicStyle.IVORY)
		v.add_child(nl)
		var xl: Label = Label.new()
		xl.text = "+%d XP" % xp_gain
		xl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		xl.add_theme_font_size_override("font_size", 12)
		xl.add_theme_color_override("font_color", Color(0.46, 0.96, 0.64))
		v.add_child(xl)

	var mission_idx: int = int(summary.get("mission_index", 0))
	var debrief: Dictionary = StoryScript.get_debrief(mission_idx, victory)
	var db_col: Color = debrief.get("color", border_col) as Color
	if _debrief_panel != null:
		var d_sb: StyleBoxFlat = GothicStyle.make_panel_style(0.88, db_col, 1, 6, Color(0.04, 0.06, 0.08))
		d_sb.content_margin_left = 14
		d_sb.content_margin_right = 14
		d_sb.content_margin_top = 8
		d_sb.content_margin_bottom = 8
		_debrief_panel.add_theme_stylebox_override("panel", d_sb)
		_debrief_speaker_lbl.text = str(debrief.get("speaker", "DEBRIEF"))
		_debrief_speaker_lbl.add_theme_color_override("font_color", db_col.lightened(0.24))
		_debrief_quote_lbl.text = str(debrief.get("quote", ""))
		_debrief_hook_lbl.text = str(debrief.get("next_hook", ""))

	var can_next: bool = victory and mission_idx + 1 < 4
	_next_btn.visible = can_next
	visible = true
	if _backdrop != null:
		_backdrop.modulate.a = 0.0
	_frame.modulate.a = 0.0
	var tw: Tween = create_tween()
	tw.set_parallel(true)
	if _backdrop != null:
		tw.tween_property(_backdrop, "modulate:a", 1.0, 0.22)
	tw.tween_property(_frame, "modulate:a", 1.0, 0.28)


func _add_stat_box(label_text: String, val_text: String, col: Color) -> void:
	var p: PanelContainer = PanelContainer.new()
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.86, GothicStyle.GOLD_DARK, 1, 4, Color(0.06, 0.08, 0.09)))
	_stats_grid.add_child(p)
	var v: VBoxContainer = VBoxContainer.new()
	v.add_theme_constant_override("separation", 2)
	p.add_child(v)
	var l1: Label = Label.new()
	l1.text = label_text
	l1.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l1.add_theme_font_size_override("font_size", 10)
	l1.add_theme_color_override("font_color", GothicStyle.MUTED)
	v.add_child(l1)
	var l2: Label = Label.new()
	l2.text = val_text
	l2.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l2.add_theme_font_size_override("font_size", 20)
	l2.add_theme_color_override("font_color", col)
	v.add_child(l2)
