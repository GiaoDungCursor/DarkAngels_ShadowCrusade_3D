extends Control

const QA_DIR: String = "C:/Users/Admin/.gemini/antigravity/brain/f4f34b2f-8bc9-4728-a487-1e1dcefbf91f/qa_captures"

var _selected_mission_idx: int = 0
var _active_tab: int = 0 # 0 = INTEL, 1 = SQUAD & DROP ZONE
var _active_ids: Array[String] = ["azrael_varro", "iolan", "marek", "rusk"]
var _reserve_ids: Array[String] = ["soren", "galen"]
var _drop_zone: Vector2i = Vector2i(2, 6)

var _rp_lbl: Label
var _stars_lbl: Label
var _sector_map_3d: SectorMap3D = null
var _sector_map: SectorMapCanvas
var _minimap: ElevationMinimapCanvas
var _dossier_title: Label
var _dossier_sub: Label
var _tab_intel_btn: Button
var _tab_squad_btn: Button
var _tab_intel_box: VBoxContainer
var _tab_squad_box: VBoxContainer

var _dossier_brief: Label
var _dossier_obj: Label
var _dossier_meta: Label
var _boss_card: PanelContainer
var _boss_portrait: TextureRect
var _boss_name_lbl: Label
var _boss_meta_lbl: Label
var _diff_buttons: Dictionary = {}
var _diff_desc_lbl: Label

var _squad_grid: GridContainer
var _intel_squad_row: HBoxContainer
var _intel_drop_lbl: Label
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
	scrim.color = Color(0.015, 0.035, 0.048, 0.56)
	scrim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(scrim)


func _build_layout() -> void:
	var margin: MarginContainer = MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 14)
	margin.add_theme_constant_override("margin_right", 14)
	margin.add_theme_constant_override("margin_top", 10)
	margin.add_theme_constant_override("margin_bottom", 12)
	add_child(margin)

	var root: VBoxContainer = VBoxContainer.new()
	root.add_theme_constant_override("separation", 10)
	margin.add_child(root)

	# TOP HEADER (Chaos Gate Chamfered Strip — compact responsive)
	var header_panel: PanelContainer = PanelContainer.new()
	var hsb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, GothicStyle.ICE_CYAN, 0.90, 10, 2)
	hsb.content_margin_left = 14
	hsb.content_margin_right = 12
	hsb.content_margin_top = 6
	hsb.content_margin_bottom = 6
	header_panel.add_theme_stylebox_override("panel", hsb)
	root.add_child(header_panel)

	var header: HBoxContainer = HBoxContainer.new()
	header.add_theme_constant_override("separation", 7)
	header_panel.add_child(header)

	var title_box: VBoxContainer = VBoxContainer.new()
	title_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title_box.add_theme_constant_override("separation", 0)
	header.add_child(title_box)
	var htitle: Label = GothicStyle.make_section_title("STRIKE CRUISER: SWORDFALL", 17, GothicStyle.GOLD_BRIGHT)
	htitle.clip_text = true
	htitle.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title_box.add_child(htitle)
	var hsub: Label = Label.new()
	hsub.text = "STRATEGIC BRIDGE  •  CALIBAN ECHO SECTOR"
	hsub.clip_text = true
	hsub.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hsub.add_theme_font_size_override("font_size", 9)
	hsub.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
	title_box.add_child(hsub)

	var rp_box: PanelContainer = PanelContainer.new()
	var rpsb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(Color(0.10, 0.08, 0.03), GothicStyle.GOLD, 0.92, 6, 1)
	rpsb.content_margin_left = 8
	rpsb.content_margin_right = 8
	rpsb.content_margin_top = 4
	rpsb.content_margin_bottom = 4
	rp_box.add_theme_stylebox_override("panel", rpsb)
	header.add_child(rp_box)
	_rp_lbl = Label.new()
	_rp_lbl.text = "120 RP"
	_rp_lbl.add_theme_font_override("font", GothicStyle.get_header_font())
	_rp_lbl.add_theme_font_size_override("font_size", 11)
	_rp_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	rp_box.add_child(_rp_lbl)

	var star_box: PanelContainer = PanelContainer.new()
	var stsb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(Color(0.04, 0.14, 0.20), GothicStyle.ICE_CYAN_BRIGHT, 0.92, 6, 1)
	stsb.content_margin_left = 8
	stsb.content_margin_right = 8
	stsb.content_margin_top = 4
	stsb.content_margin_bottom = 4
	star_box.add_theme_stylebox_override("panel", stsb)
	header.add_child(star_box)
	_stars_lbl = Label.new()
	_stars_lbl.text = "STARS 0/12"
	_stars_lbl.add_theme_font_override("font", GothicStyle.get_header_font())
	_stars_lbl.add_theme_font_size_override("font_size", 11)
	_stars_lbl.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
	star_box.add_child(_stars_lbl)

	var btn_armory: Button = _make_nav_btn("ARMORY")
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

	var btn_cinematics: Button = _make_nav_btn("CINEMATICS")
	btn_cinematics.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		_codex.open("cutscenes")
	)
	header.add_child(btn_cinematics)

	var btn_settings: Button = _make_nav_btn("SETTINGS")
	btn_settings.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		_settings.open()
	)
	header.add_child(btn_settings)

	var btn_menu: Button = _make_nav_btn("MENU", true)
	btn_menu.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		if has_node("/root/SceneTransition"):
			get_node("/root/SceneTransition").call("transition_to_scene", "res://scenes/main_menu.tscn", "RETURNING TO MENU...")
		else:
			get_tree().change_scene_to_file("res://scenes/main_menu.tscn")
	)
	header.add_child(btn_menu)

	# MAIN BODY: Planetary Holo-Map (Left) + Streamlined 2-Tab Dossier (Right)
	var body: HBoxContainer = HBoxContainer.new()
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_theme_constant_override("separation", 12)
	root.add_child(body)

	# LEFT/CENTER: Planetary Orbital Holo-Map
	var map_panel: PanelContainer = PanelContainer.new()
	map_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	map_panel.size_flags_stretch_ratio = 1.48
	var msb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(Color(0.02, 0.045, 0.065), GothicStyle.ICE_CYAN, 0.86, 12, 2)
	msb.content_margin_left = 10
	msb.content_margin_right = 10
	msb.content_margin_top = 8
	msb.content_margin_bottom = 8
	map_panel.add_theme_stylebox_override("panel", msb)
	body.add_child(map_panel)

	var map_vbox: VBoxContainer = VBoxContainer.new()
	map_vbox.add_theme_constant_override("separation", 6)
	map_panel.add_child(map_vbox)

	var mh: HBoxContainer = HBoxContainer.new()
	map_vbox.add_child(mh)
	var mt: Label = GothicStyle.make_section_title("CALIBAN ECHO SECTOR  —  ORBITAL HOLO-MAP", 12, GothicStyle.ICE_CYAN_BRIGHT)
	mt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mt.clip_text = true
	mh.add_child(mt)
	mh.add_child(GothicStyle.make_badge_label("NODE I–IV", GothicStyle.ICE_CYAN_BRIGHT, 9))

	var map_stack: Control = Control.new()
	map_stack.size_flags_vertical = Control.SIZE_EXPAND_FILL
	map_stack.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	map_stack.clip_contents = true
	map_vbox.add_child(map_stack)

	var vp_c: SubViewportContainer = SubViewportContainer.new()
	vp_c.set_anchors_preset(Control.PRESET_FULL_RECT)
	vp_c.stretch = true
	vp_c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	map_stack.add_child(vp_c)

	var sub_vp: SubViewport = SubViewport.new()
	sub_vp.own_world_3d = true
	sub_vp.world_3d = World3D.new()
	sub_vp.transparent_bg = true
	sub_vp.msaa_3d = Viewport.MSAA_2X
	sub_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp_c.add_child(sub_vp)

	_sector_map_3d = SectorMap3D.new()
	_sector_map_3d.name = "SectorMap3D"
	sub_vp.add_child(_sector_map_3d)

	_sector_map = SectorMapCanvas.new()
	_sector_map.set_anchors_preset(Control.PRESET_FULL_RECT)
	_sector_map.set_map_3d(_sector_map_3d)
	_sector_map.mission_selected.connect(func(idx: int) -> void:
		GothicStyle.play_click_safe(self)
		_selected_mission_idx = idx
		_snap_drop_zone_to_mission(idx)
		_refresh_dossier()
		_sector_map.set_selected(idx)
	)
	map_stack.add_child(_sector_map)

	# RIGHT: 2-Tab Operation Dossier (Progressive Disclosure)
	var right_panel: PanelContainer = PanelContainer.new()
	right_panel.custom_minimum_size = Vector2(390, 0)
	right_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right_panel.size_flags_stretch_ratio = 0.86
	var rsb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, GothicStyle.ICE_CYAN, 0.92, 12, 2)
	rsb.content_margin_left = 14
	rsb.content_margin_right = 14
	rsb.content_margin_top = 12
	rsb.content_margin_bottom = 12
	right_panel.add_theme_stylebox_override("panel", rsb)
	body.add_child(right_panel)

	var right_vbox: VBoxContainer = VBoxContainer.new()
	right_vbox.add_theme_constant_override("separation", 10)
	right_panel.add_child(right_vbox)

	# Header Title & Subtitle
	_dossier_title = GothicStyle.make_section_title("I. ASHEN LANDING", 21, GothicStyle.GOLD_BRIGHT)
	right_vbox.add_child(_dossier_title)
	_dossier_sub = Label.new()
	_dossier_sub.add_theme_font_size_override("font_size", 10)
	_dossier_sub.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
	right_vbox.add_child(_dossier_sub)

	# 2-Tab Switcher
	var tab_row: HBoxContainer = HBoxContainer.new()
	tab_row.add_theme_constant_override("separation", 8)
	right_vbox.add_child(tab_row)

	_tab_intel_btn = Button.new()
	_tab_intel_btn.text = "OPERATION INTEL"
	_tab_intel_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_tab_intel_btn.custom_minimum_size = Vector2(0, 34)
	_tab_intel_btn.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		_set_active_tab(0)
	)
	tab_row.add_child(_tab_intel_btn)

	_tab_squad_btn = Button.new()
	_tab_squad_btn.text = "SQUAD & DROP ZONE"
	_tab_squad_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_tab_squad_btn.custom_minimum_size = Vector2(0, 34)
	_tab_squad_btn.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		_set_active_tab(1)
	)
	tab_row.add_child(_tab_squad_btn)

	right_vbox.add_child(GothicStyle.make_divider(GothicStyle.ICE_CYAN, 1))

	# Tab Content Container
	var scroll: ScrollContainer = ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	right_vbox.add_child(scroll)

	var content_root: VBoxContainer = VBoxContainer.new()
	content_root.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	content_root.add_theme_constant_override("separation", 10)
	scroll.add_child(content_root)

	# --- TAB 0: OPERATION INTEL ---
	_tab_intel_box = VBoxContainer.new()
	_tab_intel_box.add_theme_constant_override("separation", 12)
	content_root.add_child(_tab_intel_box)

	_dossier_brief = Label.new()
	_dossier_brief.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_dossier_brief.add_theme_font_size_override("font_size", 13)
	_dossier_brief.add_theme_color_override("font_color", GothicStyle.IVORY)
	_tab_intel_box.add_child(_dossier_brief)

	var obj_panel: PanelContainer = PanelContainer.new()
	obj_panel.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(Color(0.04, 0.12, 0.16), GothicStyle.ICE_CYAN, 0.90, 8, 1))
	_tab_intel_box.add_child(obj_panel)
	var ov: VBoxContainer = VBoxContainer.new()
	ov.add_theme_constant_override("separation", 4)
	obj_panel.add_child(ov)
	ov.add_child(GothicStyle.make_section_title("PRIMARY OBJECTIVE", 10, GothicStyle.ICE_CYAN_BRIGHT))
	_dossier_obj = Label.new()
	_dossier_obj.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_dossier_obj.add_theme_font_size_override("font_size", 13)
	_dossier_obj.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	ov.add_child(_dossier_obj)
	_dossier_meta = Label.new()
	_dossier_meta.add_theme_font_size_override("font_size", 11)
	_dossier_meta.add_theme_color_override("font_color", Color(0.76, 0.88, 0.92))
	ov.add_child(_dossier_meta)

	# High-Value Boss Card (larger dramatic presentation)
	_boss_card = PanelContainer.new()
	_boss_card.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(Color(0.14, 0.04, 0.05), GothicStyle.CRIMSON, 0.92, 9, 2))
	_tab_intel_box.add_child(_boss_card)
	var brow: HBoxContainer = HBoxContainer.new()
	brow.add_theme_constant_override("separation", 14)
	_boss_card.add_child(brow)
	var bp_frame: PanelContainer = PanelContainer.new()
	bp_frame.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.95, GothicStyle.CRIMSON, 1, 3, Color(0.05, 0.02, 0.02)))
	brow.add_child(bp_frame)
	_boss_portrait = TextureRect.new()
	_boss_portrait.custom_minimum_size = Vector2(76, 76)
	_boss_portrait.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_boss_portrait.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	bp_frame.add_child(_boss_portrait)
	var bv: VBoxContainer = VBoxContainer.new()
	bv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bv.alignment = BoxContainer.ALIGNMENT_CENTER
	bv.add_theme_constant_override("separation", 3)
	brow.add_child(bv)
	bv.add_child(GothicStyle.make_section_title("HIGH-VALUE BOSS TARGET", 10, Color(1.0, 0.48, 0.42)))
	_boss_name_lbl = Label.new()
	_boss_name_lbl.add_theme_font_override("font", GothicStyle.get_header_font())
	_boss_name_lbl.add_theme_font_size_override("font_size", 16)
	_boss_name_lbl.add_theme_color_override("font_color", GothicStyle.IVORY)
	bv.add_child(_boss_name_lbl)
	_boss_meta_lbl = Label.new()
	_boss_meta_lbl.add_theme_font_size_override("font_size", 11)
	_boss_meta_lbl.add_theme_color_override("font_color", GothicStyle.AMBER)
	bv.add_child(_boss_meta_lbl)

	# Difficulty Picker
	var diff_card: PanelContainer = PanelContainer.new()
	diff_card.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(Color(0.04, 0.08, 0.11), GothicStyle.GOLD_DARK, 0.88, 8, 1))
	_tab_intel_box.add_child(diff_card)
	var dv_diff: VBoxContainer = VBoxContainer.new()
	dv_diff.add_theme_constant_override("separation", 6)
	diff_card.add_child(dv_diff)
	dv_diff.add_child(GothicStyle.make_section_title("CRUSADE DIFFICULTY", 10, GothicStyle.GOLD))
	var diff_row: HBoxContainer = HBoxContainer.new()
	diff_row.add_theme_constant_override("separation", 8)
	dv_diff.add_child(diff_row)
	for dd: Dictionary in [
		{"id": "scout", "label": "SCOUT"},
		{"id": "veteran", "label": "VETERAN"},
		{"id": "deathwing", "label": "DEATHWING"}
	]:
		var did: String = str(dd["id"])
		var db: Button = Button.new()
		db.text = str(dd["label"])
		db.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		db.custom_minimum_size = Vector2(0, 32)
		db.pressed.connect(func() -> void:
			GothicStyle.play_click_safe(self)
			if has_node("/root/CampaignManager"):
				get_node("/root/CampaignManager").call("update_setting", "difficulty", did)
		)
		diff_row.add_child(db)
		_diff_buttons[did] = db
	_diff_desc_lbl = Label.new()
	_diff_desc_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_diff_desc_lbl.add_theme_font_size_override("font_size", 10)
	_diff_desc_lbl.add_theme_color_override("font_color", Color(0.76, 0.86, 0.90))
	dv_diff.add_child(_diff_desc_lbl)

	# Active Strike Team Preview Card (fills lower dossier with high-value glanceable info)
	var sq_prev_card: PanelContainer = PanelContainer.new()
	var spsb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(Color(0.03, 0.09, 0.12), GothicStyle.ICE_CYAN, 0.88, 8, 1)
	spsb.content_margin_left = 10
	spsb.content_margin_right = 10
	spsb.content_margin_top = 8
	spsb.content_margin_bottom = 8
	sq_prev_card.add_theme_stylebox_override("panel", spsb)
	_tab_intel_box.add_child(sq_prev_card)
	var spv: VBoxContainer = VBoxContainer.new()
	spv.add_theme_constant_override("separation", 8)
	sq_prev_card.add_child(spv)
	var sph: HBoxContainer = HBoxContainer.new()
	spv.add_child(sph)
	var sp_title: Label = GothicStyle.make_section_title("ACTIVE STRIKE TEAM", 10, GothicStyle.ICE_CYAN_BRIGHT)
	sp_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sph.add_child(sp_title)
	var edit_sq_btn: Button = Button.new()
	edit_sq_btn.text = "EDIT SQUAD ->"
	edit_sq_btn.custom_minimum_size = Vector2(96, 22)
	GothicStyle.apply_chamfer_button_theme(edit_sq_btn, false, false, 8)
	edit_sq_btn.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		_set_active_tab(1)
	)
	sph.add_child(edit_sq_btn)

	_intel_squad_row = HBoxContainer.new()
	_intel_squad_row.add_theme_constant_override("separation", 6)
	spv.add_child(_intel_squad_row)

	spv.add_child(GothicStyle.make_divider(Color(GothicStyle.ICE_CYAN.r, GothicStyle.ICE_CYAN.g, GothicStyle.ICE_CYAN.b, 0.35), 1))
	_intel_drop_lbl = Label.new()
	_intel_drop_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_intel_drop_lbl.add_theme_font_size_override("font_size", 10)
	_intel_drop_lbl.add_theme_color_override("font_color", Color(0.76, 0.88, 0.94))
	spv.add_child(_intel_drop_lbl)

	# --- TAB 1: SQUAD & DROP ZONE ---
	_tab_squad_box = VBoxContainer.new()
	_tab_squad_box.visible = false
	_tab_squad_box.add_theme_constant_override("separation", 12)
	content_root.add_child(_tab_squad_box)

	var sq_head: HBoxContainer = HBoxContainer.new()
	_tab_squad_box.add_child(sq_head)
	var sq_t: Label = GothicStyle.make_section_title("CLICK HERO TO TOGGLE DEPLOY / RESERVE", 10, GothicStyle.ICE_CYAN_BRIGHT)
	sq_t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sq_head.add_child(sq_t)
	_active_count_lbl = Label.new()
	_active_count_lbl.text = "4 ACTIVE • 2 RESERVE"
	_active_count_lbl.add_theme_font_size_override("font_size", 10)
	_active_count_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	sq_head.add_child(_active_count_lbl)

	_squad_grid = GridContainer.new()
	_squad_grid.columns = 2
	_squad_grid.add_theme_constant_override("h_separation", 8)
	_squad_grid.add_theme_constant_override("v_separation", 8)
	_tab_squad_box.add_child(_squad_grid)

	var mm_card: PanelContainer = PanelContainer.new()
	mm_card.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(Color(0.03, 0.08, 0.11), GothicStyle.ICE_CYAN, 0.90, 8, 1))
	_tab_squad_box.add_child(mm_card)
	var mm_v: VBoxContainer = VBoxContainer.new()
	mm_v.add_theme_constant_override("separation", 6)
	mm_card.add_child(mm_v)
	mm_v.add_child(GothicStyle.make_section_title("ELEVATION & DROP ZONE  (CLICK BRIGHT CYAN TILE)", 10, GothicStyle.ICE_CYAN_BRIGHT))
	_minimap = ElevationMinimapCanvas.new()
	_minimap.custom_minimum_size = Vector2(0, 178)
	_minimap.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_minimap.drop_zone_picked.connect(func(pos: Vector2i) -> void:
		GothicStyle.play_click_safe(self)
		_drop_zone = pos
		_minimap.set_drop_zone(_drop_zone)
	)
	mm_v.add_child(_minimap)
	var legend_row: HBoxContainer = HBoxContainer.new()
	legend_row.alignment = BoxContainer.ALIGNMENT_CENTER
	legend_row.add_theme_constant_override("separation", 10)
	mm_v.add_child(legend_row)
	for lg: Array in [
		[GothicStyle.ICE_CYAN, "Drop Zone"],
		[GothicStyle.GOLD_BRIGHT, "Base/Obj"],
		[Color(1.0, 0.24, 0.20), "Boss/Foe"],
		[Color(0.46, 0.40, 0.26), "Bridge"]
	]:
		var item_r: HBoxContainer = HBoxContainer.new()
		item_r.add_theme_constant_override("separation", 3)
		var sw: ColorRect = ColorRect.new()
		sw.custom_minimum_size = Vector2(9, 9)
		sw.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		sw.color = lg[0] as Color
		item_r.add_child(sw)
		var lt: Label = Label.new()
		lt.text = str(lg[1])
		lt.add_theme_font_size_override("font_size", 9)
		lt.add_theme_color_override("font_color", Color(0.78, 0.88, 0.92))
		item_r.add_child(lt)
		legend_row.add_child(item_r)

	# Permanent pinned Launch CTA
	_launch_btn = Button.new()
	_launch_btn.text = "LAUNCH ORBITAL DROP"
	_launch_btn.custom_minimum_size = Vector2(0, 50)
	GothicStyle.apply_chamfer_button_theme(_launch_btn, true, false, 15)
	_launch_btn.pressed.connect(_on_launch_pressed)
	right_vbox.add_child(_launch_btn)

	_set_active_tab(0)


func _set_active_tab(idx: int) -> void:
	_active_tab = idx
	if _tab_intel_box != null:
		_tab_intel_box.visible = (idx == 0)
	if _tab_squad_box != null:
		_tab_squad_box.visible = (idx == 1)
	if _tab_intel_btn != null:
		GothicStyle.apply_chamfer_button_theme(_tab_intel_btn, idx == 0, false, 11)
	if _tab_squad_btn != null:
		GothicStyle.apply_chamfer_button_theme(_tab_squad_btn, idx == 1, false, 11)


func _make_nav_btn(txt: String, danger: bool = false) -> Button:
	var btn: Button = Button.new()
	btn.text = txt
	btn.custom_minimum_size = Vector2(84, 32)
	GothicStyle.apply_chamfer_button_theme(btn, false, danger, 9)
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
	_stars_lbl.text = "STARS %d/12" % stars

	_sector_map.refresh_data(_selected_mission_idx)
	if _sector_map_3d != null:
		var flags: Array[bool] = []
		for i: int in range(4):
			flags.append(bool(cm.call("is_mission_unlocked", i)) if cm != null else (i == 0))
		_sector_map_3d.set_state(_selected_mission_idx, flags)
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
	var active_diff: String = "scout"
	if has_node("/root/CampaignManager"):
		var s: Dictionary = get_node("/root/CampaignManager").get("settings") as Dictionary
		active_diff = str(s.get("difficulty", "scout"))
	for did_var: Variant in _diff_buttons.keys():
		var did: String = str(did_var)
		GothicStyle.apply_chamfer_button_theme(_diff_buttons[did] as Button, did == active_diff, did == "deathwing" and did == active_diff, 10)
	if _diff_desc_lbl != null and has_node("/root/GameData"):
		var gd: Node = get_node("/root/GameData")
		if gd.has_method("get_difficulty_mult"):
			var info: Dictionary = gd.call("get_difficulty_mult", active_diff)
			_diff_desc_lbl.text = str(info.get("desc", ""))


func _refresh_dossier() -> void:
	if not has_node("/root/GameData"):
		return
	var gd: Node = get_node("/root/GameData")
	var m: Dictionary = gd.call("get_map", _selected_mission_idx)
	_dossier_title.text = str(m.get("title", "")).to_upper()
	_dossier_sub.text = "%s  •  BIOME: %s" % [str(m.get("subtitle", "")).to_upper(), str(m.get("theme", "")).replace("_", " ").to_upper()]
	_dossier_brief.text = str(m.get("briefing", ""))
	_dossier_obj.text = str(m.get("objective_summary", ""))
	_dossier_meta.text = "PAR TURNS: %d   •   BASE REWARD: %d RP" % [int(m.get("par_turns", 10)), int(m.get("base_rp", 100))]

	var boss_kind: String = str(m.get("boss_kind", ""))
	if boss_kind.is_empty():
		_boss_card.visible = false
	else:
		var btpl: Dictionary = gd.call("get_enemy_template", boss_kind)
		_boss_card.visible = not btpl.is_empty()
		if not btpl.is_empty():
			_boss_portrait.texture = GothicStyle.load_texture_safe(str(btpl.get("portrait", "")))
			_boss_name_lbl.text = str(btpl.get("name", "")).to_upper()
			var active_diff: String = "scout"
			if has_node("/root/CampaignManager"):
				active_diff = str((get_node("/root/CampaignManager").get("settings") as Dictionary).get("difficulty", "scout"))
			var dm: Dictionary = gd.call("get_difficulty_mult", active_diff) as Dictionary
			var base_b_hp: int = int(btpl.get("max_hp", 0))
			var eff_b_hp: int = int(round(float(base_b_hp) * float(dm.get("enemy_hp", 1.0))))
			var hp_str: String = ("HP %d (%s)" % [eff_b_hp, active_diff.capitalize()]) if eff_b_hp != base_b_hp else ("HP %d" % base_b_hp)
			_boss_meta_lbl.text = "%s  •  ARM %d  •  %s" % [hp_str, int(btpl.get("armor", 0)), str(btpl.get("telegraph_name", ""))]
	if _sector_map_3d != null:
		var cm_d: Node = get_node("/root/CampaignManager") if has_node("/root/CampaignManager") else null
		var fl: Array[bool] = []
		for i: int in range(4):
			fl.append(bool(cm_d.call("is_mission_unlocked", i)) if cm_d != null else (i == 0))
		_sector_map_3d.set_state(_selected_mission_idx, fl)

	var unlocked: bool = true
	if has_node("/root/CampaignManager"):
		unlocked = bool(get_node("/root/CampaignManager").call("is_mission_unlocked", _selected_mission_idx))
	_launch_btn.disabled = (not unlocked) or _active_ids.is_empty()
	_launch_btn.text = "LAUNCH ORBITAL DROP" if unlocked else "LOCKED — CLEAR PREVIOUS OP"
	_minimap.set_map_data(m, _drop_zone)
	_refresh_intel_squad_preview()


func _refresh_intel_squad_preview() -> void:
	if _intel_squad_row == null:
		return
	for c: Node in _intel_squad_row.get_children():
		c.queue_free()
	var gd: Node = get_node("/root/GameData") if has_node("/root/GameData") else null
	var cm: Node = get_node("/root/CampaignManager") if has_node("/root/CampaignManager") else null
	var equipped_total: int = 0
	if cm != null:
		var eq_var: Variant = cm.get("equipped_relics")
		if eq_var is Dictionary:
			for h_k: Variant in (eq_var as Dictionary).keys():
				var slots: Variant = (eq_var as Dictionary)[h_k]
				if slots is Dictionary:
					for s_k: Variant in (slots as Dictionary).keys():
						if not str((slots as Dictionary)[s_k]).is_empty():
							equipped_total += 1

	for hid: String in _active_ids:
		var h: Dictionary = gd.call("get_hero", hid) if gd != null else {}
		if h.is_empty():
			continue
		var eff: Dictionary = cm.call("get_hero_effective_stats", hid) if cm != null else h
		var wing: String = str(h.get("wing", "greenwing"))
		var wcol: Color = GothicStyle.get_wing_color(wing)
		var chip: PanelContainer = PanelContainer.new()
		chip.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var csb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(Color(0.04, 0.12, 0.16), wcol, 0.90, 5, 1)
		csb.content_margin_left = 4
		csb.content_margin_right = 4
		csb.content_margin_top = 5
		csb.content_margin_bottom = 5
		chip.add_theme_stylebox_override("panel", csb)
		_intel_squad_row.add_child(chip)

		var cv: VBoxContainer = VBoxContainer.new()
		cv.alignment = BoxContainer.ALIGNMENT_CENTER
		cv.add_theme_constant_override("separation", 3)
		chip.add_child(cv)

		var p_cc: CenterContainer = CenterContainer.new()
		cv.add_child(p_cc)
		var tex: TextureRect = TextureRect.new()
		tex.custom_minimum_size = Vector2(44, 44)
		tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		tex.texture = GothicStyle.load_texture_safe(str(h.get("portrait", "")))
		p_cc.add_child(tex)

		var short_nm: String = str(h.get("name", ""))
		if " " in short_nm:
			short_nm = short_nm.get_slice(" ", 1)
		var nl: Label = Label.new()
		nl.text = short_nm.to_upper()
		nl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		nl.clip_text = true
		nl.add_theme_font_override("font", GothicStyle.get_header_font())
		nl.add_theme_font_size_override("font_size", 9)
		nl.add_theme_color_override("font_color", GothicStyle.IVORY)
		cv.add_child(nl)

		var rl: Label = Label.new()
		rl.text = "RK%d • HP %d" % [int(eff.get("rank", 1)), int(eff.get("max_hp", 0))]
		rl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		rl.add_theme_font_size_override("font_size", 8)
		rl.add_theme_color_override("font_color", wcol.lightened(0.25))
		cv.add_child(rl)

	if _intel_drop_lbl != null:
		_intel_drop_lbl.text = "DROP ZONE (%d,%d)  •  %d ACTIVE / %d RESERVE  •  RELICS EQUIPPED: %d" % [_drop_zone.x, _drop_zone.y, _active_ids.size(), _reserve_ids.size(), equipped_total]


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
		var wing: String = str(h.get("wing", "greenwing"))

		var card: PanelContainer = PanelContainer.new()
		card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var bcol: Color = GothicStyle.ICE_CYAN_BRIGHT if is_active else Color(0.32, 0.38, 0.42)
		var bgcol: Color = Color(0.05, 0.18, 0.25) if is_active else Color(0.04, 0.06, 0.08)
		var csb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(bgcol, bcol, 0.92, 7, 2 if is_active else 1)
		csb.content_margin_left = 6
		csb.content_margin_right = 8
		csb.content_margin_top = 6
		csb.content_margin_bottom = 6
		card.add_theme_stylebox_override("panel", csb)
		card.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		card.gui_input.connect(func(ev: InputEvent) -> void:
			if ev is InputEventMouseButton and (ev as InputEventMouseButton).pressed and (ev as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
				_toggle_hero(hid)
		)
		_squad_grid.add_child(card)

		var row: HBoxContainer = HBoxContainer.new()
		row.add_theme_constant_override("separation", 8)
		row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		card.add_child(row)

		var tex: TextureRect = TextureRect.new()
		tex.custom_minimum_size = Vector2(46, 52)
		tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		tex.texture = GothicStyle.load_texture_safe(str(h.get("portrait", "")))
		tex.mouse_filter = Control.MOUSE_FILTER_IGNORE
		row.add_child(tex)

		var meta: VBoxContainer = VBoxContainer.new()
		meta.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		meta.alignment = BoxContainer.ALIGNMENT_CENTER
		meta.add_theme_constant_override("separation", 2)
		meta.mouse_filter = Control.MOUSE_FILTER_IGNORE
		row.add_child(meta)

		var nl: Label = Label.new()
		nl.text = str(h.get("name", "")).to_upper()
		nl.clip_text = true
		nl.add_theme_font_override("font", GothicStyle.get_header_font())
		nl.add_theme_font_size_override("font_size", 10)
		nl.add_theme_color_override("font_color", Color(0.95, 0.99, 1.0) if is_active else GothicStyle.MUTED)
		nl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		meta.add_child(nl)

		var role_map: Dictionary = {
			"azrael_varro": "CAPTAIN",
			"iolan": "PLASMA",
			"marek": "MEDIC",
			"rusk": "ASSASSIN",
			"soren": "HEAVY",
			"galen": "PSYKER"
		}
		var role_txt: String = str(role_map.get(hid, GothicStyle.get_wing_label(wing)))
		var wl: Label = Label.new()
		wl.text = "%s • RK%d • HP %d" % [role_txt, int(eff.get("rank", 1)), int(eff.get("max_hp", 0))]
		wl.add_theme_font_size_override("font_size", 8)
		wl.add_theme_color_override("font_color", GothicStyle.get_wing_color(wing))
		wl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		meta.add_child(wl)

		var st_lbl: Label = Label.new()
		st_lbl.text = "● DEPLOYED" if is_active else "○ RESERVE"
		st_lbl.add_theme_font_size_override("font_size", 9)
		st_lbl.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT if is_active else GothicStyle.AMBER)
		st_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		meta.add_child(st_lbl)

	_active_count_lbl.text = "%d / 4 ACTIVE  •  %d RESERVE" % [_active_ids.size(), _reserve_ids.size()]
	_refresh_intel_squad_preview()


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
	if _launch_btn != null:
		_launch_btn.disabled = true
	if has_node("/root/CampaignManager"):
		var cm: Node = get_node("/root/CampaignManager")
		cm.set("pending_mission_index", _selected_mission_idx)
		cm.set("pending_active_hero_ids", _active_ids.duplicate())
		cm.set("pending_reserve_hero_ids", _reserve_ids.duplicate())
		cm.set("pending_drop_zone", _drop_zone)
		cm.call("save_game")
	if has_node("/root/SceneTransition"):
		get_node("/root/SceneTransition").call("transition_to_scene", "res://scenes/battlefield.tscn", "ORBITAL INSERTION...", true)
	else:
		get_tree().change_scene_to_file("res://scenes/battlefield.tscn")


func _check_qa_capture() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	if args.has("--qa-capture-armory"):
		DirAccess.make_dir_recursive_absolute(QA_DIR)
		var hero_id: String = "azrael_varro"
		var out_name: String = "/qa_armory_v2.png"
		for a: String in args:
			if a.begins_with("--qa-hero="):
				hero_id = a.substr(10).strip_edges()
				out_name = "/qa_%s_v2_armory.png" % hero_id
		_armory.open(hero_id)
		await get_tree().create_timer(0.85).timeout
		await RenderingServer.frame_post_draw
		var img_a: Image = get_viewport().get_texture().get_image()
		if img_a != null:
			var pa: String = QA_DIR + out_name
			img_a.save_png(pa)
			print("QA_SAVED: ", pa)
		get_tree().quit(0)
		return
	if not args.has("--qa-capture-warroom"):
		return
	var tag: String = "v3"
	for a: String in args:
		if a.begins_with("--qa-tag="):
			tag = a.substr(9).strip_edges()
	DirAccess.make_dir_recursive_absolute(QA_DIR)
	_set_active_tab(0)
	await get_tree().create_timer(0.55).timeout
	await RenderingServer.frame_post_draw
	var img1: Image = get_viewport().get_texture().get_image()
	if img1 != null:
		var p1: String = QA_DIR + "/qa_war_room_%s_intel.png" % tag
		img1.save_png(p1)
		print("QA_SAVED: ", p1)

	_set_active_tab(1)
	await get_tree().create_timer(0.35).timeout
	await RenderingServer.frame_post_draw
	var img2: Image = get_viewport().get_texture().get_image()
	if img2 != null:
		var p2: String = QA_DIR + "/qa_war_room_%s_squad.png" % tag
		img2.save_png(p2)
		print("QA_SAVED: ", p2)

	get_tree().quit(0)


# ---------- Inner Canvas: Holographic Planetary Sector Map ----------

class SectorMapCanvas extends Control:
	signal mission_selected(idx: int)

	const NODE_NORM: Array[Vector2] = [
		Vector2(0.08, 0.78),
		Vector2(0.36, 0.34),
		Vector2(0.64, 0.66),
		Vector2(0.90, 0.22)
	]

	var _selected_idx: int = 0
	var _hovered_idx: int = -1
	var _t: float = 0.0
	var _font: Font = null
	var _hdr_font: Font = null
	var _stars: Array[Dictionary] = []
	var _map_3d: SectorMap3D = null

	func set_map_3d(m: SectorMap3D) -> void:
		_map_3d = m

	func _ready() -> void:
		_font = GothicStyle.get_ui_font()
		_hdr_font = GothicStyle.get_header_font()
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		var rng: RandomNumberGenerator = RandomNumberGenerator.new()
		rng.seed = 40001
		for _i: int in range(110):
			_stars.append({
				"u": rng.randf(),
				"v": rng.randf(),
				"r": rng.randf_range(0.7, 1.9),
				"phase": rng.randf_range(0.0, TAU),
				"col": Color(0.72, 0.90, 1.0) if rng.randf() < 0.7 else Color(1.0, 0.90, 0.72)
			})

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
		if _map_3d != null and is_instance_valid(_map_3d):
			var sp: Vector2 = _map_3d.get_planet_screen_pos(idx)
			if sp.x > 0.0 and sp.y > 0.0:
				return sp
		var pad_x: float = clampf(size.x * 0.13, 56.0, 88.0)
		var pad_y: float = clampf(size.y * 0.11, 52.0, 76.0)
		var usable_w: float = maxf(60.0, size.x - pad_x * 2.0)
		var usable_h: float = maxf(60.0, size.y - pad_y * 2.0)
		return Vector2(pad_x + usable_w * NODE_NORM[idx].x, pad_y + usable_h * NODE_NORM[idx].y)

	func _gui_input(event: InputEvent) -> void:
		if event is InputEventMouseMotion:
			var mm: InputEventMouseMotion = event as InputEventMouseMotion
			_hovered_idx = -1
			for i: int in range(4):
				if mm.position.distance_to(_get_node_pos(i)) <= 52.0:
					_hovered_idx = i
					break
		elif event is InputEventMouseButton and (event as InputEventMouseButton).pressed and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
			var mb: InputEventMouseButton = event as InputEventMouseButton
			for i: int in range(4):
				if mb.position.distance_to(_get_node_pos(i)) <= 52.0:
					mission_selected.emit(i)
					return

	func _draw() -> void:
		if _font == null:
			_font = GothicStyle.get_ui_font()
		if _hdr_font == null:
			_hdr_font = GothicStyle.get_header_font()

		var center: Vector2 = size * 0.5
		var max_r: float = minf(size.x, size.y) * 0.46

		# Transparent cosmic starfield & holographic radar rings behind/over live 3D planets
		for st: Dictionary in _stars:
			var tw: float = 0.45 + 0.55 * sin(_t * 1.8 + float(st["phase"]))
			var sc: Color = st["col"] as Color
			draw_circle(Vector2(float(st["u"]) * size.x, float(st["v"]) * size.y), float(st["r"]), Color(sc.r, sc.g, sc.b, 0.22 + 0.36 * tw))

		# Holographic Ice-Cyan orbital rings & degree ticks
		for ring_i: int in range(1, 5):
			var r: float = max_r * (float(ring_i) / 4.0)
			draw_arc(center, r, 0.0, TAU, 72, Color(GothicStyle.ICE_CYAN.r, GothicStyle.ICE_CYAN.g, GothicStyle.ICE_CYAN.b, 0.12 if ring_i < 4 else 0.24), 1.0)
		for deg_i: int in range(0, 360, 15):
			var a: float = deg_to_rad(float(deg_i))
			var inner_f: float = 0.96 if deg_i % 45 == 0 else 0.982
			draw_line(center + Vector2(cos(a), sin(a)) * (max_r * inner_f), center + Vector2(cos(a), sin(a)) * max_r, Color(GothicStyle.ICE_CYAN_BRIGHT.r, GothicStyle.ICE_CYAN_BRIGHT.g, GothicStyle.ICE_CYAN_BRIGHT.b, 0.24), 1.1)
		draw_line(Vector2(18, center.y), Vector2(size.x - 18, center.y), Color(GothicStyle.ICE_CYAN.r, GothicStyle.ICE_CYAN.g, GothicStyle.ICE_CYAN.b, 0.08), 1.0)
		draw_line(Vector2(center.x, 18), Vector2(center.x, size.y - 18), Color(GothicStyle.ICE_CYAN.r, GothicStyle.ICE_CYAN.g, GothicStyle.ICE_CYAN.b, 0.08), 1.0)

		# Soft orbiting radar sweep cone
		var sweep_ang: float = _t * 0.32
		var sweep_pts: PackedVector2Array = PackedVector2Array([center])
		for k: int in range(12):
			var aa: float = sweep_ang - float(k) * 0.032
			sweep_pts.append(center + Vector2(cos(aa), sin(aa)) * max_r)
		draw_colored_polygon(sweep_pts, Color(GothicStyle.ICE_CYAN.r, GothicStyle.ICE_CYAN.g, GothicStyle.ICE_CYAN.b, 0.035))
		draw_line(center, center + Vector2(cos(sweep_ang), sin(sweep_ang)) * max_r, Color(GothicStyle.ICE_CYAN_BRIGHT.r, GothicStyle.ICE_CYAN_BRIGHT.g, GothicStyle.ICE_CYAN_BRIGHT.b, 0.20), 1.2)

		var gd: Node = get_node("/root/GameData") if has_node("/root/GameData") else null
		var cm: Node = get_node("/root/CampaignManager") if has_node("/root/CampaignManager") else null

		# Dashed orbital transit arcs between planets
		for i: int in range(3):
			var p0: Vector2 = _get_node_pos(i)
			var p1: Vector2 = _get_node_pos(i + 1)
			var ctrl: Vector2 = (p0 + p1) * 0.5 + Vector2(0.0, -56.0 if i % 2 == 0 else 56.0)
			var unlocked_next: bool = true
			if cm != null:
				unlocked_next = bool(cm.call("is_mission_unlocked", i + 1))
			var arc_col: Color = Color(GothicStyle.ICE_CYAN_BRIGHT.r, GothicStyle.ICE_CYAN_BRIGHT.g, GothicStyle.ICE_CYAN_BRIGHT.b, 0.72) if unlocked_next else Color(0.46, 0.56, 0.64, 0.44)
			for s: int in range(0, 26, 2):
				var u0: float = float(s) / 26.0
				var u1: float = float(s + 1) / 26.0
				var q0: Vector2 = (1.0 - u0) * (1.0 - u0) * p0 + 2.0 * (1.0 - u0) * u0 * ctrl + u0 * u0 * p1
				var q1: Vector2 = (1.0 - u1) * (1.0 - u1) * p0 + 2.0 * (1.0 - u1) * u1 * ctrl + u1 * u1 * p1
				draw_line(q0, q1, arc_col, 2.0 if unlocked_next else 1.2)

		# 4 Biome Planet Orbs + Nebula Glow + Reticle + Swordfall Cruiser
		var planet_cols: Array[Color] = [
			Color(1.0, 0.42, 0.14), # Op I Magma
			Color(0.32, 0.94, 0.36), # Op II Acid
			Color(0.96, 0.80, 0.34), # Op III Basilica
			Color(0.76, 0.32, 1.0) # Op IV Warp
		]
		var romans: Array[String] = ["I", "II", "III", "IV"]
		for i: int in range(4):
			var pos: Vector2 = _get_node_pos(i)
			var map_data: Dictionary = gd.call("get_map", i) if gd != null else {}
			var m_id: String = str(map_data.get("id", ""))
			var pcol: Color = planet_cols[i]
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
			var is_hov: bool = (i == _hovered_idx)
			var pulse: float = 0.5 + 0.5 * sin(_t * 3.8 + float(i))

			# Live 3D shader globe renders underneath! Overlay ONLY crisp targeting reticles & labels
			var pr: float = _map_3d.get_planet_screen_radius(i, size.y) if (_map_3d != null and is_instance_valid(_map_3d)) else 38.0
			draw_arc(pos, pr + 6.0, 0.0, TAU, 40, Color(GothicStyle.ICE_CYAN_BRIGHT.r, GothicStyle.ICE_CYAN_BRIGHT.g, GothicStyle.ICE_CYAN_BRIGHT.b, 0.65 if is_sel else 0.16), 1.8 if is_sel else 1.0)

			# Rotating target-lock reticle on selected or hovered planet
			if is_sel or is_hov:
				var rot_r: float = pr + 14.0 + pulse * 3.5
				var base_a: float = _t * 0.85
				var lock_col: Color = GothicStyle.GOLD_BRIGHT if is_sel else GothicStyle.ICE_CYAN_BRIGHT
				for bi: int in range(4):
					var ba: float = base_a + float(bi) * (PI * 0.5)
					draw_arc(pos, rot_r, ba - 0.32, ba + 0.32, 8, lock_col, 2.2 if is_sel else 1.5)

			# Roman badge tucked cleanly in upper-left corner of title tag (doesn't cover the 3D globe!)
			var title_txt: String = str(map_data.get("title", "Op %d" % (i + 1))).to_upper()
			var ts: Vector2 = _hdr_font.get_string_size(title_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 10)
			var tag_w: float = ts.x + 18.0
			var tag_x: float = clampf(pos.x - tag_w * 0.5, 8.0, maxf(8.0, size.x - tag_w - 8.0))
			var tag_y: float = clampf(pos.y + pr + 14.0, 12.0, maxf(12.0, size.y - 44.0))
			var tag_r: Rect2 = Rect2(tag_x, tag_y, tag_w, 20.0)
			var tag_cx: float = tag_r.position.x + tag_w * 0.5
			draw_rect(tag_r, Color(0.025, 0.06, 0.09, 0.92), true)
			draw_rect(tag_r, GothicStyle.ICE_CYAN_BRIGHT if is_sel else (pcol if unlocked else Color(0.32, 0.38, 0.42)), false, 1.5 if is_sel else 1.0)
			draw_string(_hdr_font, Vector2(tag_cx - ts.x * 0.5, tag_r.position.y + 13.5), title_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, GothicStyle.GOLD_BRIGHT if is_sel else GothicStyle.IVORY)

			var status_txt: String = "LOCKED" if not unlocked else (("★ %d/3" % stars) if cleared else "ACTIVE")
			var ss: Vector2 = _font.get_string_size(status_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 9)
			draw_string(_font, Vector2(tag_cx - ss.x * 0.5, tag_r.position.y + 33.0), status_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 9, GothicStyle.GOLD_BRIGHT if cleared else (GothicStyle.ICE_CYAN_BRIGHT if unlocked else GothicStyle.MUTED))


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
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.02, 0.05, 0.07, 0.96), true)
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
				var rect: Rect2 = Rect2(float(x) * cw + 0.8, float(y) * ch + 0.8, cw - 1.6, ch - 1.6)
				var col: Color = Color(0.16, 0.22, 0.26)
				if ch_tile == "#":
					col = Color(0.07, 0.11, 0.14)
				elif ch_tile == "v":
					col = Color(0.03, 0.02, 0.05)
				elif ch_tile == "b":
					col = Color(0.46, 0.40, 0.26)
				elif ch_tile == "D":
					col = GothicStyle.ICE_CYAN
				elif ch_tile == "B" or ch_tile == "O":
					col = GothicStyle.GOLD_BRIGHT
				elif ch_tile == "X":
					col = Color(0.28, 0.88, 0.96)
				elif ch_tile == "W":
					col = Color(1.0, 0.24, 0.20)
				elif ch_tile == "E":
					col = Color(0.84, 0.26, 0.22)
				elif ch_tile == "P":
					col = Color(0.42, 0.44, 0.46)
				elif ch_tile == "C":
					col = Color(0.28, 0.36, 0.38)
				elif ch_tile == "h":
					col = Color(0.88, 0.42, 0.14)
				else:
					var shade: float = clampf(0.16 + float(maxi(0, elev)) * 0.13, 0.12, 0.48)
					col = Color(shade * 0.92, shade * 1.0, shade * 1.08)
				draw_rect(rect, col, true)
				if Vector2i(x, y) == _drop_zone:
					draw_rect(rect, GothicStyle.GOLD_BRIGHT, false, 2.2)
		draw_rect(Rect2(Vector2.ZERO, size), GothicStyle.ICE_CYAN, false, 1.2)
