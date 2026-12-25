extends Control

const QA_OUTPUT_PATH: String = "C:/Users/Admin/.gemini/antigravity/brain/f4f34b2f-8bc9-4728-a487-1e1dcefbf91f/qa_captures/qa_war_room.png"

var _selected_mission_idx: int = 0
var _active_ids: Array[String] = ["azrael_varro", "iolan", "marek", "rusk"]
var _reserve_ids: Array[String] = ["soren", "galen"]
var _drop_zone: Vector2i = Vector2i(2, 6)

var _rp_lbl: Label
var _stars_lbl: Label
var _sector_map: SectorMapCanvas
var _minimap: ElevationMinimapCanvas
var _dossier_title: Label
var _dossier_sub: Label
var _dossier_brief: Label
var _dossier_obj: Label
var _dossier_meta: Label
var _boss_card: PanelContainer
var _boss_portrait: TextureRect
var _boss_name_lbl: Label
var _boss_meta_lbl: Label
var _diff_buttons: Dictionary = {}
var _squad_grid: GridContainer
var _active_count_lbl: Label
var _launch_btn: Button

var _armory: ArmoryPanel
var _codex: CodexPanel
var _settings: SettingsDialog


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	_load_from_campaign()
	_build_backdrop()
	_build_layout()
	_build_modals()
	_connect_signals()
	_refresh_all()
	if has_node("/root/AudioManager"):
		get_node("/root/AudioManager").call("play_menu_music")
	_check_qa_capture()


func _load_from_campaign() -> void:
	if not has_node("/root/CampaignManager"):
		return
	var cm: Node = get_node("/root/CampaignManager")
	_selected_mission_idx = clampi(int(cm.get("pending_mission_index")), 0, 3)
	var a_raw: Variant = cm.get("pending_active_hero_ids")
	if a_raw is Array and (a_raw as Array).size() > 0:
		_active_ids.clear()
		for h: Variant in (a_raw as Array):
			_active_ids.append(str(h))
	var r_raw: Variant = cm.get("pending_reserve_hero_ids")
	if r_raw is Array:
		_reserve_ids.clear()
		for h: Variant in (r_raw as Array):
			_reserve_ids.append(str(h))
	var dz: Variant = cm.get("pending_drop_zone")
	if dz is Vector2i:
		_drop_zone = dz as Vector2i


func _connect_signals() -> void:
	if has_node("/root/CampaignManager"):
		var cm: Node = get_node("/root/CampaignManager")
		if not cm.campaign_changed.is_connected(_refresh_all):
			cm.campaign_changed.connect(_refresh_all)
		if not cm.settings_changed.is_connected(_refresh_diff_buttons):
			cm.settings_changed.connect(_refresh_diff_buttons)


func _build_backdrop() -> void:
	var bg: TextureRect = TextureRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	bg.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	bg.texture = GothicStyle.load_texture_safe("res://assets/images/backgrounds/bg_war_room.png")
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)

	var scrim: ColorRect = ColorRect.new()
	scrim.set_anchors_preset(Control.PRESET_FULL_RECT)
	scrim.color = Color(0.02, 0.04, 0.04, 0.66)
	scrim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(scrim)


func _build_layout() -> void:
	var margin: MarginContainer = MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 22)
	margin.add_theme_constant_override("margin_right", 22)
	margin.add_theme_constant_override("margin_top", 16)
	margin.add_theme_constant_override("margin_bottom", 18)
	add_child(margin)

	var root: VBoxContainer = VBoxContainer.new()
	root.add_theme_constant_override("separation", 12)
	margin.add_child(root)

	# TOP HEADER
	var header_panel: PanelContainer = PanelContainer.new()
	header_panel.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.90, GothicStyle.GOLD, 1, 5))
	root.add_child(header_panel)

	var header: HBoxContainer = HBoxContainer.new()
	header.add_theme_constant_override("separation", 12)
	header_panel.add_child(header)

	var title_box: VBoxContainer = VBoxContainer.new()
	title_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title_box.add_theme_constant_override("separation", 0)
	header.add_child(title_box)
	title_box.add_child(GothicStyle.make_section_title("STRIKE CRUISER: SWORDFALL", 20, GothicStyle.GOLD_BRIGHT))
	var hsub: Label = Label.new()
	hsub.text = "STRATEGIC WAR ROOM  •  CALIBAN ECHO SECTOR OPERATIONS"
	hsub.add_theme_font_size_override("font_size", 10)
	hsub.add_theme_color_override("font_color", Color(0.56, 0.84, 0.66))
	title_box.add_child(hsub)

	var rp_box: PanelContainer = PanelContainer.new()
	rp_box.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.92, GothicStyle.GOLD, 1, 4, Color(0.11, 0.09, 0.04)))
	header.add_child(rp_box)
	_rp_lbl = Label.new()
	_rp_lbl.text = "120 RP"
	_rp_lbl.add_theme_font_size_override("font_size", 14)
	_rp_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	rp_box.add_child(_rp_lbl)

	var star_box: PanelContainer = PanelContainer.new()
	star_box.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.92, GothicStyle.EMERALD_BRIGHT, 1, 4, Color(0.05, 0.12, 0.08)))
	header.add_child(star_box)
	_stars_lbl = Label.new()
	_stars_lbl.text = "STARS: 0 / 12"
	_stars_lbl.add_theme_font_size_override("font_size", 14)
	_stars_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	star_box.add_child(_stars_lbl)

	var btn_armory: Button = _make_nav_btn("RELIC ARMORY")
	btn_armory.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		_armory.open()
	)
	header.add_child(btn_armory)

	var btn_codex: Button = _make_nav_btn("CODEX")
	btn_codex.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		_codex.open("lore")
	)
	header.add_child(btn_codex)

	var btn_settings: Button = _make_nav_btn("SETTINGS")
	btn_settings.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		_settings.open()
	)
	header.add_child(btn_settings)

	var btn_menu: Button = _make_nav_btn("MAIN MENU", true)
	btn_menu.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		get_tree().change_scene_to_file("res://scenes/main_menu.tscn")
	)
	header.add_child(btn_menu)

	# MAIN BODY: Sector Map (Left/Center) + Dossier & Deployment (Right)
	var body: HBoxContainer = HBoxContainer.new()
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_theme_constant_override("separation", 14)
	root.add_child(body)

	# LEFT/CENTER: Sector Map
	var map_panel: PanelContainer = PanelContainer.new()
	map_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	map_panel.size_flags_stretch_ratio = 1.38
	map_panel.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.84, GothicStyle.GOLD_DARK, 1, 6, Color(0.03, 0.05, 0.05)))
	body.add_child(map_panel)

	var map_vbox: VBoxContainer = VBoxContainer.new()
	map_vbox.add_theme_constant_override("separation", 6)
	map_panel.add_child(map_vbox)

	var mh: HBoxContainer = HBoxContainer.new()
	map_vbox.add_child(mh)
	var mt: Label = GothicStyle.make_section_title("CALIBAN ECHO SECTOR — ORBITAL HOLO-MAP", 13, GothicStyle.GOLD)
	mt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mh.add_child(mt)
	mh.add_child(GothicStyle.make_badge_label("SELECT OPERATION I–IV", GothicStyle.EMERALD_BRIGHT, 9))

	_sector_map = SectorMapCanvas.new()
	_sector_map.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_sector_map.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_sector_map.mission_selected.connect(func(idx: int) -> void:
		GothicStyle.play_click_safe(self)
		_selected_mission_idx = idx
		_snap_drop_zone_to_mission(idx)
		_refresh_dossier()
		_sector_map.set_selected(idx)
	)
	map_vbox.add_child(_sector_map)

	# RIGHT: Operation Dossier & Deployment Prep
	var right_panel: PanelContainer = PanelContainer.new()
	right_panel.custom_minimum_size = Vector2(510, 0)
	right_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right_panel.size_flags_stretch_ratio = 0.92
	right_panel.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.90, GothicStyle.GOLD, 1, 6, Color(0.04, 0.06, 0.06)))
	body.add_child(right_panel)

	var right_vbox: VBoxContainer = VBoxContainer.new()
	right_vbox.add_theme_constant_override("separation", 8)
	right_panel.add_child(right_vbox)

	var scroll: ScrollContainer = ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	right_vbox.add_child(scroll)

	var d_vbox: VBoxContainer = VBoxContainer.new()
	d_vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	d_vbox.add_theme_constant_override("separation", 8)
	scroll.add_child(d_vbox)

	_dossier_title = GothicStyle.make_section_title("I. ASHEN LANDING", 20, GothicStyle.GOLD_BRIGHT)
	d_vbox.add_child(_dossier_title)
	_dossier_sub = Label.new()
	_dossier_sub.add_theme_font_size_override("font_size", 11)
	_dossier_sub.add_theme_color_override("font_color", GothicStyle.EMERALD_BRIGHT.lightened(0.3))
	d_vbox.add_child(_dossier_sub)

	_dossier_brief = Label.new()
	_dossier_brief.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_dossier_brief.add_theme_font_size_override("font_size", 12)
	_dossier_brief.add_theme_color_override("font_color", GothicStyle.IVORY)
	d_vbox.add_child(_dossier_brief)

	var obj_panel: PanelContainer = PanelContainer.new()
	obj_panel.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.84, GothicStyle.GOLD_DARK, 1, 3, Color(0.06, 0.09, 0.07)))
	d_vbox.add_child(obj_panel)
	var ov: VBoxContainer = VBoxContainer.new()
	ov.add_theme_constant_override("separation", 2)
	obj_panel.add_child(ov)
	_dossier_obj = Label.new()
	_dossier_obj.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_dossier_obj.add_theme_font_size_override("font_size", 12)
	_dossier_obj.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	ov.add_child(_dossier_obj)
	_dossier_meta = Label.new()
	_dossier_meta.add_theme_font_size_override("font_size", 10)
	_dossier_meta.add_theme_color_override("font_color", GothicStyle.MUTED)
	ov.add_child(_dossier_meta)

	# Boss Portrait Card
	_boss_card = PanelContainer.new()
	_boss_card.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.88, GothicStyle.CRIMSON, 1, 4, Color(0.11, 0.05, 0.05)))
	d_vbox.add_child(_boss_card)
	var brow: HBoxContainer = HBoxContainer.new()
	brow.add_theme_constant_override("separation", 10)
	_boss_card.add_child(brow)
	_boss_portrait = TextureRect.new()
	_boss_portrait.custom_minimum_size = Vector2(56, 56)
	_boss_portrait.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_boss_portrait.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	brow.add_child(_boss_portrait)
	var bv: VBoxContainer = VBoxContainer.new()
	bv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bv.add_theme_constant_override("separation", 2)
	brow.add_child(bv)
	bv.add_child(GothicStyle.make_section_title("HIGH-VALUE BOSS TARGET", 9, GothicStyle.CRIMSON.lightened(0.3)))
	_boss_name_lbl = Label.new()
	_boss_name_lbl.add_theme_font_size_override("font_size", 13)
	_boss_name_lbl.add_theme_color_override("font_color", GothicStyle.IVORY)
	bv.add_child(_boss_name_lbl)
	_boss_meta_lbl = Label.new()
	_boss_meta_lbl.add_theme_font_size_override("font_size", 10)
	_boss_meta_lbl.add_theme_color_override("font_color", GothicStyle.AMBER)
	bv.add_child(_boss_meta_lbl)

	# Difficulty picker
	var diff_row: HBoxContainer = HBoxContainer.new()
	diff_row.add_theme_constant_override("separation", 6)
	d_vbox.add_child(diff_row)
	var dl: Label = Label.new()
	dl.text = "DIFFICULTY:"
	dl.add_theme_font_size_override("font_size", 10)
	dl.add_theme_color_override("font_color", GothicStyle.MUTED)
	diff_row.add_child(dl)
	for dd: Dictionary in [
		{"id": "scout", "label": "SCOUT"},
		{"id": "veteran", "label": "VETERAN"},
		{"id": "deathwing", "label": "DEATHWING"}
	]:
		var did: String = str(dd["id"])
		var db: Button = Button.new()
		db.text = str(dd["label"])
		db.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		db.custom_minimum_size = Vector2(0, 26)
		GothicStyle.apply_button_theme(db, false, false, 10)
		db.pressed.connect(func() -> void:
			GothicStyle.play_click_safe(self)
			if has_node("/root/CampaignManager"):
				get_node("/root/CampaignManager").call("update_setting", "difficulty", did)
		)
		diff_row.add_child(db)
		_diff_buttons[did] = db

	# Squad Picker (4 Active / 2 Reserve)
	var sq_head: HBoxContainer = HBoxContainer.new()
	d_vbox.add_child(sq_head)
	var sq_t: Label = GothicStyle.make_section_title("DEPLOY SQUAD (CLICK TO TOGGLE)", 11, GothicStyle.GOLD)
	sq_t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sq_head.add_child(sq_t)
	_active_count_lbl = Label.new()
	_active_count_lbl.text = "4 ACTIVE • 2 RESERVE"
	_active_count_lbl.add_theme_font_size_override("font_size", 10)
	_active_count_lbl.add_theme_color_override("font_color", Color(0.45, 0.94, 0.62))
	sq_head.add_child(_active_count_lbl)

	_squad_grid = GridContainer.new()
	_squad_grid.columns = 3
	_squad_grid.add_theme_constant_override("h_separation", 6)
	_squad_grid.add_theme_constant_override("v_separation", 6)
	d_vbox.add_child(_squad_grid)

	# 18x14 Elevation & Drop Zone Minimap
	var mm_head: HBoxContainer = HBoxContainer.new()
	d_vbox.add_child(mm_head)
	var mm_t: Label = GothicStyle.make_section_title("ELEVATION & DROP ZONE (CLICK GREEN TILE)", 10, GothicStyle.GOLD)
	mm_t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mm_head.add_child(mm_t)
	_minimap = ElevationMinimapCanvas.new()
	_minimap.custom_minimum_size = Vector2(0, 148)
	_minimap.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_minimap.drop_zone_picked.connect(func(pos: Vector2i) -> void:
		GothicStyle.play_click_safe(self)
		_drop_zone = pos
		_minimap.set_drop_zone(_drop_zone)
	)
	d_vbox.add_child(_minimap)

	# Launch button pinned at bottom
	_launch_btn = Button.new()
	_launch_btn.text = "LAUNCH ORBITAL DROP"
	_launch_btn.custom_minimum_size = Vector2(0, 48)
	GothicStyle.apply_button_theme(_launch_btn, true, false, 16)
	var ls_n: StyleBoxFlat = GothicStyle.make_button_style("normal", true, false, 4)
	ls_n.border_color = GothicStyle.GOLD_BRIGHT
	ls_n.set_border_width_all(2)
	ls_n.shadow_color = Color(0.95, 0.78, 0.25, 0.35)
	ls_n.shadow_size = 10
	_launch_btn.add_theme_stylebox_override("normal", ls_n)
	_launch_btn.pressed.connect(_on_launch_pressed)
	right_vbox.add_child(_launch_btn)


func _make_nav_btn(txt: String, danger: bool = false) -> Button:
	var btn: Button = Button.new()
	btn.text = txt
	btn.custom_minimum_size = Vector2(106, 34)
	GothicStyle.apply_button_theme(btn, false, danger, 11)
	return btn


func _build_modals() -> void:
	_armory = ArmoryPanel.new()
	add_child(_armory)
	_codex = CodexPanel.new()
	add_child(_codex)
	_settings = SettingsDialog.new()
	add_child(_settings)


func _snap_drop_zone_to_mission(idx: int) -> void:
	if not has_node("/root/GameData"):
		return
	var map_data: Dictionary = get_node("/root/GameData").call("get_map", idx)
	var layout: Array = map_data.get("layout", [])
	for y: int in range(layout.size()):
		var row_str: String = str(layout[y])
		for x: int in range(row_str.length()):
			if row_str[x] == "D":
				_drop_zone = Vector2i(x, y)
				return


func _refresh_all() -> void:
	if _rp_lbl == null:
		return
	var cm: Node = get_node("/root/CampaignManager") if has_node("/root/CampaignManager") else null
	var rp: int = int(cm.get("requisition_points")) if cm != null else 120
	var stars: int = int(cm.call("get_total_stars")) if cm != null else 0
	_rp_lbl.text = "%d RP" % rp
	_stars_lbl.text = "STARS: %d / 12" % stars

	_sector_map.refresh_data(_selected_mission_idx)
	_refresh_diff_buttons()
	_refresh_squad_picker()
	_refresh_dossier()
	_publish_playtest_state()


func _publish_playtest_state() -> void:
	if not OS.has_feature("web"):
		return
	var cm: Node = get_node("/root/CampaignManager") if has_node("/root/CampaignManager") else null
	var rp: int = int(cm.get("requisition_points")) if cm != null else 120
	var stars: int = int(cm.call("get_total_stars")) if cm != null else 0
	var diff: String = "scout"
	if cm != null and cm.get("settings") is Dictionary:
		diff = str((cm.get("settings") as Dictionary).get("difficulty", "scout"))
	var payload: String = JSON.stringify({
		"scene": "war_room",
		"mission_index": _selected_mission_idx,
		"difficulty": diff,
		"active_squad": _active_ids,
		"rp": rp,
		"stars": stars
	})
	JavaScriptBridge.eval("window.__OHMYGAME_PLAYTEST__ = () => (%s);" % payload)


func _refresh_diff_buttons() -> void:
	var active_diff: String = "veteran"
	if has_node("/root/CampaignManager"):
		var s: Dictionary = get_node("/root/CampaignManager").get("settings") as Dictionary
		active_diff = str(s.get("difficulty", "veteran"))
	for did_var: Variant in _diff_buttons.keys():
		var did: String = str(did_var)
		GothicStyle.apply_button_theme(_diff_buttons[did] as Button, did == active_diff, did == "deathwing" and did == active_diff, 10)


func _refresh_dossier() -> void:
	if not has_node("/root/GameData"):
		return
	var gd: Node = get_node("/root/GameData")
	var m: Dictionary = gd.call("get_map", _selected_mission_idx)
	_dossier_title.text = str(m.get("title", "")).to_upper()
	_dossier_sub.text = "%s  •  BIOME: %s" % [str(m.get("subtitle", "")).to_upper(), str(m.get("theme", "")).replace("_", " ").to_upper()]
	_dossier_brief.text = str(m.get("briefing", ""))
	_dossier_obj.text = "OBJECTIVE: %s" % str(m.get("objective_summary", ""))
	_dossier_meta.text = "PAR TURNS: %d  •  BASE REWARD: %d RP" % [int(m.get("par_turns", 10)), int(m.get("base_rp", 100))]

	var boss_kind: String = str(m.get("boss_kind", ""))
	if boss_kind.is_empty():
		_boss_card.visible = false
	else:
		var btpl: Dictionary = gd.call("get_enemy_template", boss_kind)
		_boss_card.visible = not btpl.is_empty()
		if not btpl.is_empty():
			_boss_portrait.texture = GothicStyle.load_texture_safe(str(btpl.get("portrait", "")))
			_boss_name_lbl.text = str(btpl.get("name", ""))
			_boss_meta_lbl.text = "HP %d • ARM %d • %s" % [int(btpl.get("max_hp", 0)), int(btpl.get("armor", 0)), str(btpl.get("telegraph_name", ""))]

	var unlocked: bool = true
	if has_node("/root/CampaignManager"):
		unlocked = bool(get_node("/root/CampaignManager").call("is_mission_unlocked", _selected_mission_idx))
	_launch_btn.disabled = (not unlocked) or _active_ids.is_empty()
	_launch_btn.text = "LAUNCH ORBITAL DROP" if unlocked else "LOCKED — CLEAR PREVIOUS OP"
	_minimap.set_map_data(m, _drop_zone)


func _refresh_squad_picker() -> void:
	for c: Node in _squad_grid.get_children():
		c.queue_free()
	if not has_node("/root/GameData"):
		return
	var gd: Node = get_node("/root/GameData")
	var cm: Node = get_node("/root/CampaignManager") if has_node("/root/CampaignManager") else null
	var heroes: Array = gd.call("get_heroes")
	for h_var: Variant in heroes:
		if not (h_var is Dictionary):
			continue
		var h: Dictionary = h_var as Dictionary
		var hid: String = str(h.get("id", ""))
		var is_active: bool = _active_ids.has(hid)
		var eff: Dictionary = cm.call("get_hero_effective_stats", hid) if cm != null else h

		var card: PanelContainer = PanelContainer.new()
		card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var bcol: Color = GothicStyle.EMERALD_BRIGHT.lightened(0.25) if is_active else GothicStyle.GOLD_DARK
		var bgcol: Color = Color(0.08, 0.22, 0.14) if is_active else Color(0.06, 0.07, 0.08)
		card.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.90, bcol, 2 if is_active else 1, 3, bgcol))
		card.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		card.gui_input.connect(func(ev: InputEvent) -> void:
			if ev is InputEventMouseButton and (ev as InputEventMouseButton).pressed and (ev as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
				_toggle_hero(hid)
		)
		_squad_grid.add_child(card)

		var v: VBoxContainer = VBoxContainer.new()
		v.add_theme_constant_override("separation", 2)
		v.mouse_filter = Control.MOUSE_FILTER_IGNORE
		card.add_child(v)

		var top: HBoxContainer = HBoxContainer.new()
		top.add_theme_constant_override("separation", 6)
		top.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_child(top)
		var tex: TextureRect = TextureRect.new()
		tex.custom_minimum_size = Vector2(36, 36)
		tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		tex.texture = GothicStyle.load_texture_safe(str(h.get("portrait", "")))
		tex.mouse_filter = Control.MOUSE_FILTER_IGNORE
		top.add_child(tex)
		var meta: VBoxContainer = VBoxContainer.new()
		meta.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		meta.add_theme_constant_override("separation", 0)
		meta.mouse_filter = Control.MOUSE_FILTER_IGNORE
		top.add_child(meta)
		var nl: Label = Label.new()
		nl.text = str(h.get("name", "")).get_slice(" ", 1) if " " in str(h.get("name", "")) else str(h.get("name", ""))
		nl.add_theme_font_size_override("font_size", 11)
		nl.add_theme_color_override("font_color", GothicStyle.IVORY if is_active else GothicStyle.MUTED)
		nl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		meta.add_child(nl)
		var sl: Label = Label.new()
		sl.text = "ACTIVE" if is_active else "RESERVE"
		sl.add_theme_font_size_override("font_size", 9)
		sl.add_theme_color_override("font_color", Color(0.45, 0.96, 0.62) if is_active else GothicStyle.AMBER)
		sl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		meta.add_child(sl)
		var rk: Label = Label.new()
		rk.text = "RK%d • HP%d" % [int(eff.get("rank", 1)), int(eff.get("max_hp", 0))]
		rk.add_theme_font_size_override("font_size", 9)
		rk.add_theme_color_override("font_color", GothicStyle.GOLD_DARK.lightened(0.35))
		rk.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_child(rk)

	_active_count_lbl.text = "%d / 4 ACTIVE  •  %d RESERVE" % [_active_ids.size(), _reserve_ids.size()]


func _toggle_hero(hid: String) -> void:
	GothicStyle.play_click_safe(self)
	if _active_ids.has(hid):
		if _active_ids.size() <= 1:
			return
		_active_ids.erase(hid)
		if not _reserve_ids.has(hid):
			_reserve_ids.append(hid)
	else:
		if _active_ids.size() >= 4:
			var swapped: String = str(_active_ids.pop_back())
			if not _reserve_ids.has(swapped):
				_reserve_ids.append(swapped)
		_reserve_ids.erase(hid)
		_active_ids.append(hid)
	_refresh_squad_picker()
	_refresh_dossier()


func _on_launch_pressed() -> void:
	GothicStyle.play_click_safe(self)
	if has_node("/root/CampaignManager"):
		var cm: Node = get_node("/root/CampaignManager")
		cm.set("pending_mission_index", _selected_mission_idx)
		cm.set("pending_active_hero_ids", _active_ids.duplicate())
		cm.set("pending_reserve_hero_ids", _reserve_ids.duplicate())
		cm.set("pending_drop_zone", _drop_zone)
		cm.call("save_game")
	get_tree().change_scene_to_file("res://scenes/battlefield.tscn")


func _check_qa_capture() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	if not args.has("--qa-capture-warroom"):
		return
	await get_tree().create_timer(0.55).timeout
	await RenderingServer.frame_post_draw
	var img: Image = get_viewport().get_texture().get_image()
	if img != null:
		DirAccess.make_dir_recursive_absolute(QA_OUTPUT_PATH.get_base_dir())
		var err: Error = img.save_png(QA_OUTPUT_PATH)
		print("QA War Room Capture saved (%s): err=%d" % [QA_OUTPUT_PATH, err])
	get_tree().quit(0)


# ---------- Inner Canvas: Interactive Sector Holo-Map ----------

class SectorMapCanvas extends Control:
	signal mission_selected(idx: int)

	const NODE_NORM: Array[Vector2] = [
		Vector2(0.18, 0.72),
		Vector2(0.40, 0.42),
		Vector2(0.64, 0.62),
		Vector2(0.84, 0.28)
	]

	var _selected_idx: int = 0
	var _t: float = 0.0
	var _font: Font = null

	func _ready() -> void:
		_font = ThemeDB.fallback_font
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND

	func _process(delta: float) -> void:
		_t += delta
		queue_redraw()

	func refresh_data(sel_idx: int) -> void:
		_selected_idx = sel_idx
		queue_redraw()

	func set_selected(sel_idx: int) -> void:
		_selected_idx = sel_idx
		queue_redraw()

	func _get_node_pos(idx: int) -> Vector2:
		return Vector2(size.x * NODE_NORM[idx].x, size.y * NODE_NORM[idx].y)

	func _gui_input(event: InputEvent) -> void:
		if event is InputEventMouseButton and (event as InputEventMouseButton).pressed and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
			var mb: InputEventMouseButton = event as InputEventMouseButton
			for i: int in range(4):
				if mb.position.distance_to(_get_node_pos(i)) <= 48.0:
					mission_selected.emit(i)
					return

	func _draw() -> void:
		if _font == null:
			_font = ThemeDB.fallback_font
		# Subtle tactical radar rings
		var center: Vector2 = size * 0.5
		var max_r: float = minf(size.x, size.y) * 0.46
		for ring_i: int in range(1, 5):
			var r: float = max_r * (float(ring_i) / 4.0)
			draw_arc(center, r, 0.0, TAU, 64, Color(0.18, 0.42, 0.28, 0.22), 1.0)
		draw_line(Vector2(20, center.y), Vector2(size.x - 20, center.y), Color(0.18, 0.42, 0.28, 0.14), 1.0)
		draw_line(Vector2(center.x, 20), Vector2(center.x, size.y - 20), Color(0.18, 0.42, 0.28, 0.14), 1.0)

		# Orbiting sweep line
		var sweep_ang: float = _t * 0.35
		draw_line(center, center + Vector2(cos(sweep_ang), sin(sweep_ang)) * max_r, Color(0.32, 0.85, 0.52, 0.16), 1.5)

		# Connecting orbital arcs between Ops
		for i: int in range(3):
			var p0: Vector2 = _get_node_pos(i)
			var p1: Vector2 = _get_node_pos(i + 1)
			var ctrl: Vector2 = (p0 + p1) * 0.5 + Vector2(0.0, -56.0 if i % 2 == 0 else 56.0)
			var pts: PackedVector2Array = PackedVector2Array()
			for s: int in range(25):
				var u: float = float(s) / 24.0
				var q: Vector2 = (1.0 - u) * (1.0 - u) * p0 + 2.0 * (1.0 - u) * u * ctrl + u * u * p1
				pts.append(q)
			var unlocked_next: bool = true
			if has_node("/root/CampaignManager"):
				unlocked_next = bool(get_node("/root/CampaignManager").call("is_mission_unlocked", i + 1))
			draw_polyline(pts, Color(0.86, 0.70, 0.28, 0.65 if unlocked_next else 0.24), 2.0)

		# Operation nodes
		var gd: Node = get_node("/root/GameData") if has_node("/root/GameData") else null
		var cm: Node = get_node("/root/CampaignManager") if has_node("/root/CampaignManager") else null
		for i: int in range(4):
			var pos: Vector2 = _get_node_pos(i)
			var map_data: Dictionary = gd.call("get_map", i) if gd != null else {}
			var m_id: String = str(map_data.get("id", ""))
			var accent: Color = map_data.get("accent_color", GothicStyle.GOLD) as Color
			var unlocked: bool = bool(cm.call("is_mission_unlocked", i)) if cm != null else (i == 0)
			var cleared: bool = false
			var stars: int = 0
			if cm != null:
				var recs: Dictionary = cm.get("mission_records") as Dictionary
				if recs.has(m_id):
					var rec: Dictionary = recs[m_id] as Dictionary
					cleared = bool(rec.get("cleared", false))
					stars = int(rec.get("best_stars", 0))
			var is_sel: bool = (i == _selected_idx)
			var pulse: float = 0.5 + 0.5 * sin(_t * 3.8 + float(i))

			if is_sel:
				draw_arc(pos, 34.0 + pulse * 6.0, 0.0, TAU, 40, Color(GothicStyle.GOLD_BRIGHT.r, GothicStyle.GOLD_BRIGHT.g, GothicStyle.GOLD_BRIGHT.b, 0.45 + 0.35 * pulse), 2.2)

			draw_circle(pos, 26.0, Color(0.04, 0.06, 0.06, 0.94))
			var ring_col: Color = GothicStyle.GOLD_BRIGHT if is_sel else (accent if unlocked else GothicStyle.MUTED)
			draw_arc(pos, 26.0, 0.0, TAU, 36, ring_col, 2.8 if is_sel else 1.8)
			draw_circle(pos, 14.0, Color(accent.r, accent.g, accent.b, 0.85 if unlocked else 0.25))

			var romans: Array[String] = ["I", "II", "III", "IV"]
			var num_s: Vector2 = _font.get_string_size(romans[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 14)
			draw_string(_font, pos + Vector2(-num_s.x * 0.5, 5.0), romans[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 14, GothicStyle.IVORY)

			var title_txt: String = str(map_data.get("title", "Op %d" % (i + 1))).to_upper()
			var ts: Vector2 = _font.get_string_size(title_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 11)
			draw_rect(Rect2(pos.x - ts.x * 0.5 - 6.0, pos.y + 32.0, ts.x + 12.0, 20.0), Color(0.03, 0.05, 0.05, 0.88), true)
			draw_rect(Rect2(pos.x - ts.x * 0.5 - 6.0, pos.y + 32.0, ts.x + 12.0, 20.0), ring_col, false, 1.0)
			draw_string(_font, Vector2(pos.x - ts.x * 0.5, pos.y + 46.0), title_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, GothicStyle.GOLD_BRIGHT if is_sel else GothicStyle.IVORY)

			var status_txt: String = ""
			if not unlocked:
				status_txt = "LOCKED"
			elif cleared:
				status_txt = "%d/3 STARS" % stars
			else:
				status_txt = "ACTIVE"
			var ss: Vector2 = _font.get_string_size(status_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 10)
			draw_string(_font, Vector2(pos.x - ss.x * 0.5, pos.y + 66.0), status_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, GothicStyle.GOLD_BRIGHT if cleared else (Color(0.45, 0.96, 0.62) if unlocked else GothicStyle.MUTED))


# ---------- Inner Canvas: 18x14 Elevation & Drop Zone Minimap ----------

class ElevationMinimapCanvas extends Control:
	signal drop_zone_picked(pos: Vector2i)

	var _map_data: Dictionary = {}
	var _drop_zone: Vector2i = Vector2i(2, 6)

	func _ready() -> void:
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND

	func set_map_data(m: Dictionary, dz: Vector2i) -> void:
		_map_data = m
		_drop_zone = dz
		queue_redraw()

	func set_drop_zone(dz: Vector2i) -> void:
		_drop_zone = dz
		queue_redraw()

	func _gui_input(event: InputEvent) -> void:
		if event is InputEventMouseButton and (event as InputEventMouseButton).pressed and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
			var mb: InputEventMouseButton = event as InputEventMouseButton
			var cw: float = size.x / 18.0
			var ch: float = size.y / 14.0
			var gx: int = clampi(int(mb.position.x / cw), 0, 17)
			var gy: int = clampi(int(mb.position.y / ch), 0, 13)
			var layout: Array = _map_data.get("layout", [])
			if gy < layout.size() and gx < str(layout[gy]).length():
				if str(layout[gy])[gx] == "D":
					drop_zone_picked.emit(Vector2i(gx, gy))

	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.03, 0.04, 0.05, 0.95), true)
		var layout: Array = _map_data.get("layout", [])
		var elevs: Array = _map_data.get("elevation", [])
		if layout.is_empty():
			return
		var cw: float = size.x / 18.0
		var ch: float = size.y / 14.0
		for y: int in range(mini(14, layout.size())):
			var row_l: String = str(layout[y])
			var row_e: String = str(elevs[y]) if y < elevs.size() else ""
			for x: int in range(mini(18, row_l.length())):
				var ch_tile: String = row_l[x]
				var elev: int = 0
				if x < row_e.length():
					var ec: String = row_e[x]
					elev = -1 if (ec == "-" or ec == "v") else (ec.to_int() if ec.is_valid_int() else 0)
				var rect: Rect2 = Rect2(float(x) * cw + 0.5, float(y) * ch + 0.5, cw - 1.0, ch - 1.0)
				var col: Color = Color(0.16, 0.18, 0.19)
				if ch_tile == "#":
					col = Color(0.09, 0.10, 0.12)
				elif ch_tile == "v":
					col = Color(0.05, 0.03, 0.07)
				elif ch_tile == "b":
					col = Color(0.42, 0.36, 0.24)
				elif ch_tile == "D":
					col = Color(0.18, 0.72, 0.42)
				elif ch_tile == "B" or ch_tile == "O":
					col = Color(0.92, 0.74, 0.22)
				elif ch_tile == "X":
					col = Color(0.28, 0.88, 0.96)
				elif ch_tile == "W":
					col = Color(0.96, 0.22, 0.18)
				elif ch_tile == "E":
					col = Color(0.76, 0.24, 0.22)
				elif ch_tile == "P":
					col = Color(0.38, 0.36, 0.34)
				elif ch_tile == "C":
					col = Color(0.28, 0.32, 0.30)
				elif ch_tile == "h":
					col = Color(0.78, 0.38, 0.12)
				else:
					var shade: float = clampf(0.18 + float(maxi(0, elev)) * 0.12, 0.12, 0.48)
					col = Color(shade, shade * 0.98, shade * 0.94)
				draw_rect(rect, col, true)
				if Vector2i(x, y) == _drop_zone:
					draw_rect(rect, GothicStyle.GOLD_BRIGHT, false, 2.0)
		draw_rect(Rect2(Vector2.ZERO, size), GothicStyle.GOLD_DARK, false, 1.0)
