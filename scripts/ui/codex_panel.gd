class_name CodexPanel
extends CanvasLayer

signal closed

const TABS: Array[Dictionary] = [
	{"id": "lore", "label": "CHAPTER LORE"},
	{"id": "cutscenes", "label": "CUTSCENES"},
	{"id": "heroes", "label": "HEROES & SKILLS"},
	{"id": "bestiary", "label": "BESTIARY"},
	{"id": "tactics", "label": "TACTICS & CONTROLS"}
]

var _active_tab: String = "tactics"
var _tab_buttons: Dictionary = {}
var _content_vbox: VBoxContainer
var _cs_director: CutsceneDirector3D = null


func _init() -> void:
	layer = 46
	visible = false


func _ready() -> void:
	_build_ui()
	_cs_director = CutsceneDirector3D.new()
	_cs_director.name = "CodexCutsceneDirector"
	add_child(_cs_director)


func open(initial_tab: String = "tactics") -> void:
	_active_tab = initial_tab
	_refresh_tab()
	visible = true


func close() -> void:
	GothicStyle.play_click_safe(self)
	visible = false
	closed.emit()


func _get_gd() -> Node:
	if is_inside_tree() and has_node("/root/GameData"):
		return get_node("/root/GameData")
	return null


func _build_ui() -> void:
	var backdrop: ColorRect = ColorRect.new()
	backdrop.set_anchors_preset(Control.PRESET_FULL_RECT)
	backdrop.color = Color(0.01, 0.02, 0.03, 0.82)
	add_child(backdrop)

	var margin: MarginContainer = MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 60)
	margin.add_theme_constant_override("margin_right", 60)
	margin.add_theme_constant_override("margin_top", 38)
	margin.add_theme_constant_override("margin_bottom", 38)
	add_child(margin)

	var frame: PanelContainer = PanelContainer.new()
	frame.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, GothicStyle.ICE_CYAN, 0.96, 12, 2))
	margin.add_child(frame)

	var root: VBoxContainer = VBoxContainer.new()
	root.add_theme_constant_override("separation", 10)
	frame.add_child(root)

	# Header
	var header: HBoxContainer = HBoxContainer.new()
	root.add_child(header)
	var title: Label = GothicStyle.make_section_title("LIBRARIUM CODEX — CALIBAN ECHO ARCHIVE", 21, GothicStyle.ICE_CYAN_BRIGHT)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(title)
	var close_btn: Button = Button.new()
	close_btn.text = "CLOSE"
	close_btn.custom_minimum_size = Vector2(96, 34)
	GothicStyle.apply_chamfer_button_theme(close_btn, false, true, 11)
	close_btn.pressed.connect(close)
	header.add_child(close_btn)

	# Tabs
	var tab_row: HBoxContainer = HBoxContainer.new()
	tab_row.add_theme_constant_override("separation", 8)
	root.add_child(tab_row)
	for td: Dictionary in TABS:
		var tid: String = str(td["id"])
		var btn: Button = Button.new()
		btn.text = str(td["label"])
		btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		btn.custom_minimum_size = Vector2(0, 36)
		GothicStyle.apply_chamfer_button_theme(btn, tid == _active_tab, false, 11)
		btn.pressed.connect(_on_tab_selected.bind(tid))
		tab_row.add_child(btn)
		_tab_buttons[tid] = btn

	root.add_child(GothicStyle.make_divider(GothicStyle.ICE_CYAN, 1))

	var scroll: ScrollContainer = ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	root.add_child(scroll)

	_content_vbox = VBoxContainer.new()
	_content_vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_content_vbox.add_theme_constant_override("separation", 12)
	scroll.add_child(_content_vbox)


func _on_tab_selected(tid: String) -> void:
	GothicStyle.play_click_safe(self)
	_active_tab = tid
	_refresh_tab()


func _refresh_tab() -> void:
	for tid_var: Variant in _tab_buttons.keys():
		var tid: String = str(tid_var)
		GothicStyle.apply_button_theme(_tab_buttons[tid] as Button, tid == _active_tab, false, 12)

	for c: Node in _content_vbox.get_children():
		c.queue_free()

	match _active_tab:
		"lore":
			_populate_lore()
		"cutscenes":
			_populate_cutscenes()
		"heroes":
			_populate_heroes()
		"bestiary":
			_populate_bestiary()
		"tactics":
			_populate_tactics()


func _make_entry_card(title_text: String, body_text: String, accent: Color = GothicStyle.GOLD, badge_text: String = "") -> PanelContainer:
	var p: PanelContainer = PanelContainer.new()
	p.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.86, Color(accent.r, accent.g, accent.b, 0.72), 1, 4, Color(0.05, 0.07, 0.08)))
	var v: VBoxContainer = VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	p.add_child(v)
	var h: HBoxContainer = HBoxContainer.new()
	h.add_theme_constant_override("separation", 8)
	v.add_child(h)
	var tl: Label = GothicStyle.make_section_title(title_text, 15, accent.lightened(0.22))
	tl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(tl)
	if not badge_text.is_empty():
		h.add_child(GothicStyle.make_badge_label(badge_text, accent, 10))
	var bl: Label = Label.new()
	bl.text = body_text
	bl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	bl.add_theme_font_size_override("font_size", 13)
	bl.add_theme_color_override("font_color", GothicStyle.IVORY)
	v.add_child(bl)
	return p


func _populate_lore() -> void:
	_content_vbox.add_child(_make_entry_card(
		"THE FIRST LEGION — THE ECHO OF CALIBAN",
		"Aboard the strike cruiser Swordfall, elements of the Fourth Company, Deathwing Terminators, and Ravenwing outriders converge upon the fractured Caliban Echo Sector. Four war-torn theaters hold the key to purging an Ork WAAAGH!, a Genestealer Broodlord infestation, and the sinister hand of Fallen Lord Malakor.",
		GothicStyle.GOLD,
		"ARCHIVE I"
	))
	_content_vbox.add_child(GothicStyle.make_section_title("CAMPAIGN CHRONICLE — ACTS I–IV", 14, GothicStyle.ICE_CYAN_BRIGHT))
	var chapters: Array = StoryScript.get_codex_story_chapters()
	var cm_lore: Node = get_node("/root/CampaignManager") if is_inside_tree() and has_node("/root/CampaignManager") else null
	for ci: int in range(chapters.size()):
		var ch: Dictionary = chapters[ci] as Dictionary
		var unlocked_act: bool = (ci == 0) or (cm_lore != null and bool(cm_lore.call("is_mission_unlocked", ci)))
		var ch_body: String = str(ch.get("body", "")) if unlocked_act else "[CLASSIFIED — CLEAR PREVIOUS OPERATION TO DECRYPT ARCHIVE]"
		_content_vbox.add_child(_make_entry_card(
			str(ch.get("title", "")),
			ch_body,
			ch.get("color", GothicStyle.GOLD) as Color if unlocked_act else GothicStyle.MUTED,
			str(ch.get("badge", "ACT")) if unlocked_act else "LOCKED"
		))
	var gd: Node = _get_gd()
	if gd != null:
		var entries: Array = gd.call("get_codex_entries")
		for e_var: Variant in entries:
			if e_var is Dictionary:
				var e: Dictionary = e_var as Dictionary
				if str(e.get("category", "")) == "Chapter Lore":
					_content_vbox.add_child(_make_entry_card(
						str(e.get("title", "")),
						str(e.get("body", "")),
						GothicStyle.EMERALD_BRIGHT,
						"LORE"
					))
		_content_vbox.add_child(GothicStyle.make_section_title("CRUSADE THEATERS OF WAR", 14, GothicStyle.GOLD))
		var maps: Array = gd.call("get_maps")
		for m_var: Variant in maps:
			if m_var is Dictionary:
				var m: Dictionary = m_var as Dictionary
				_content_vbox.add_child(_make_entry_card(
					str(m.get("title", "")) + " — " + str(m.get("subtitle", "")),
					"%s\n\nPrimary Objective: %s • Par Turns: %d • Base Reward: %d RP" % [
						str(m.get("briefing", "")),
						str(m.get("objective_summary", "")),
						int(m.get("par_turns", 10)),
						int(m.get("base_rp", 100))
					],
					m.get("accent_color", GothicStyle.GOLD),
					str(m.get("theme", "")).replace("_", " ").to_upper()
				))


func _populate_cutscenes() -> void:
	_content_vbox.add_child(_make_entry_card(
		"CUTSCENE THEATER — 14 CAMPAIGN SCENES",
		"Watch the full story arc of Dark Angels: Shadow Crusade. Storyboard scenes play immediately over artwork; 3D scenes launch live inside the battle diorama and return cleanly here when finished or skipped. Press ENTER to advance lines, or SPACE / ESC to skip.",
		GothicStyle.GOLD_BRIGHT,
		"THEATER"
	))

	var catalog: Array[Dictionary] = StoryScript.get_theater_catalog()
	for entry: Dictionary in catalog:
		var sid: String = str(entry.get("id", ""))
		var mode: String = str(entry.get("mode", "3d"))
		var m_idx: int = int(entry.get("mission_idx", 0))
		var accent: Color = entry.get("accent_color", GothicStyle.GOLD) as Color
		var is_sb: bool = (mode == "storyboard")
		var speakers_arr: Array = entry.get("speakers", []) as Array
		var cast_list: PackedStringArray = PackedStringArray()
		for sp: Variant in speakers_arr:
			cast_list.append(str(sp))

		var card: PanelContainer = PanelContainer.new()
		card.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.88, Color(accent.r, accent.g, accent.b, 0.78), 1, 4, Color(0.04, 0.06, 0.08)))
		_content_vbox.add_child(card)

		var row: HBoxContainer = HBoxContainer.new()
		row.add_theme_constant_override("separation", 14)
		row.alignment = BoxContainer.ALIGNMENT_CENTER
		card.add_child(row)

		var info: VBoxContainer = VBoxContainer.new()
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		info.add_theme_constant_override("separation", 4)
		row.add_child(info)

		var hdr: HBoxContainer = HBoxContainer.new()
		hdr.add_theme_constant_override("separation", 8)
		info.add_child(hdr)
		hdr.add_child(GothicStyle.make_badge_label(str(entry.get("act_label", "")), accent, 9))
		var tl: Label = GothicStyle.make_section_title(str(entry.get("title", "")), 14, accent.lightened(0.24))
		tl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		hdr.add_child(tl)
		hdr.add_child(GothicStyle.make_badge_label("%d SHOTS" % int(entry.get("shot_count", 1)), GothicStyle.ICE_CYAN_BRIGHT, 9))

		var syn: Label = Label.new()
		syn.text = str(entry.get("synopsis", ""))
		syn.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		syn.add_theme_font_size_override("font_size", 12)
		syn.add_theme_color_override("font_color", GothicStyle.IVORY)
		info.add_child(syn)

		var cast_lbl: Label = Label.new()
		cast_lbl.text = "Cast: " + ", ".join(cast_list)
		cast_lbl.add_theme_font_size_override("font_size", 10)
		cast_lbl.add_theme_color_override("font_color", GothicStyle.MUTED)
		info.add_child(cast_lbl)

		var watch_btn: Button = Button.new()
		watch_btn.text = "WATCH" if is_sb else "WATCH 3D"
		watch_btn.custom_minimum_size = Vector2(116, 40)
		watch_btn.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		GothicStyle.apply_chamfer_button_theme(watch_btn, is_sb, false, 11)
		watch_btn.pressed.connect(_on_watch_cutscene.bind(sid, mode, m_idx))
		row.add_child(watch_btn)


func _on_watch_cutscene(scene_id: String, mode: String, mission_idx: int) -> void:
	GothicStyle.play_click_safe(self)
	if mode == "storyboard":
		if _cs_director != null and not _cs_director.is_playing:
			_cs_director.play_storyboard(scene_id)
		return
	var cm: Node = get_node_or_null("/root/CampaignManager")
	var ret_path: String = "res://scenes/war_room.tscn"
	if get_tree().current_scene != null and not get_tree().current_scene.scene_file_path.is_empty():
		ret_path = get_tree().current_scene.scene_file_path
	if cm != null:
		cm.set("cutscene_preview_request", {
			"scene_id": scene_id,
			"mission_idx": mission_idx,
			"return_scene": ret_path
		})
	visible = false
	if has_node("/root/SceneTransition"):
		get_node("/root/SceneTransition").call("transition_to_scene", "res://scenes/battlefield.tscn", "LOADING CINEMATIC...", true)
	else:
		get_tree().change_scene_to_file("res://scenes/battlefield.tscn")


func _populate_heroes() -> void:
	var gd: Node = _get_gd()
	if gd == null:
		return
	var heroes: Array = gd.call("get_heroes")
	for h_var: Variant in heroes:
		if not (h_var is Dictionary):
			continue
		var h: Dictionary = h_var as Dictionary
		var wing: String = str(h.get("wing", "greenwing"))
		var w_col: Color = GothicStyle.get_wing_color(wing)
		var card: PanelContainer = PanelContainer.new()
		card.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.86, Color(w_col.r, w_col.g, w_col.b, 0.72), 1, 4, Color(0.05, 0.07, 0.08)))
		_content_vbox.add_child(card)

		var row: HBoxContainer = HBoxContainer.new()
		row.add_theme_constant_override("separation", 14)
		card.add_child(row)

		var tex: TextureRect = TextureRect.new()
		tex.custom_minimum_size = Vector2(96, 112)
		tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		tex.texture = GothicStyle.load_texture_safe(str(h.get("portrait", "")))
		row.add_child(tex)

		var info: VBoxContainer = VBoxContainer.new()
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		info.add_theme_constant_override("separation", 4)
		row.add_child(info)

		var head: HBoxContainer = HBoxContainer.new()
		head.add_theme_constant_override("separation", 8)
		info.add_child(head)
		var nl: Label = GothicStyle.make_section_title("%s — %s" % [str(h.get("name", "")), str(h.get("title", ""))], 15, GothicStyle.GOLD_BRIGHT)
		nl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		head.add_child(nl)
		head.add_child(GothicStyle.make_badge_label(GothicStyle.get_wing_label(wing), w_col, 9))

		var stats: Label = Label.new()
		stats.text = "HP %d  •  ARM %d  •  DMG %d  •  CRIT %d%%  •  MOV %d  •  RNG %d" % [
			int(h.get("max_hp", 0)), int(h.get("armor", 0)), int(h.get("base_damage", 0)),
			int(h.get("crit_chance", 0)), int(h.get("move_range", 0)), int(h.get("weapon_range", 0))
		]
		stats.add_theme_font_size_override("font_size", 11)
		stats.add_theme_color_override("font_color", Color(0.46, 0.94, 0.62))
		info.add_child(stats)

		var pas: Label = Label.new()
		pas.text = "Passive — %s: %s" % [str(h.get("passive_name", "")), str(h.get("passive_desc", ""))]
		pas.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		pas.add_theme_font_size_override("font_size", 12)
		pas.add_theme_color_override("font_color", GothicStyle.IVORY)
		info.add_child(pas)

		for sk_var: Variant in h.get("skills", []):
			if sk_var is Dictionary:
				var sk: Dictionary = sk_var as Dictionary
				var sl: Label = Label.new()
				sl.text = "  [%s] %s (%d AP, %d CP, CD %dt) — %s" % [
					str(sk.get("hotkey", "")), str(sk.get("name", "")),
					int(sk.get("ap_cost", 1)), int(sk.get("cp_cost", 0)),
					int(sk.get("cooldown", 1)), str(sk.get("description", ""))
				]
				sl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
				sl.add_theme_font_size_override("font_size", 11)
				sl.add_theme_color_override("font_color", (sk.get("color", GothicStyle.GOLD) as Color).lightened(0.25))
				info.add_child(sl)


func _populate_bestiary() -> void:
	var gd: Node = _get_gd()
	if gd == null:
		return
	var enemies: Array = gd.call("get_enemies")
	var bosses: Array[Dictionary] = []
	var troops: Array[Dictionary] = []
	for e_var: Variant in enemies:
		if e_var is Dictionary:
			var e: Dictionary = e_var as Dictionary
			if bool(e.get("is_boss", false)):
				bosses.append(e)
			else:
				troops.append(e)

	_content_vbox.add_child(GothicStyle.make_section_title("HIGH-VALUE BOSS TARGETS", 14, GothicStyle.CRIMSON.lightened(0.25)))
	for b: Dictionary in bosses:
		var accent: Color = b.get("accent", GothicStyle.CRIMSON)
		var card: PanelContainer = PanelContainer.new()
		card.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.90, accent, 2, 4, Color(0.09, 0.05, 0.06)))
		_content_vbox.add_child(card)
		var row: HBoxContainer = HBoxContainer.new()
		row.add_theme_constant_override("separation", 14)
		card.add_child(row)
		var tex: TextureRect = TextureRect.new()
		tex.custom_minimum_size = Vector2(108, 118)
		tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		tex.texture = GothicStyle.load_texture_safe(str(b.get("portrait", "")))
		row.add_child(tex)
		var v: VBoxContainer = VBoxContainer.new()
		v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		v.add_theme_constant_override("separation", 5)
		row.add_child(v)
		var h: HBoxContainer = HBoxContainer.new()
		v.add_child(h)
		var tl: Label = GothicStyle.make_section_title(str(b.get("name", "")).to_upper(), 16, accent.lightened(0.28))
		tl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(tl)
		h.add_child(GothicStyle.make_badge_label("BOSS • %s" % str(b.get("faction", "")).to_upper(), GothicStyle.CRIMSON, 10))
		var sl: Label = Label.new()
		sl.text = "HP %d  •  ARM %d  •  DMG %d  •  CRIT %d%%  •  MOV %d  •  RNG %d  •  XP +%d" % [
			int(b.get("max_hp", 0)), int(b.get("armor", 0)), int(b.get("base_damage", 0)),
			int(b.get("crit_chance", 0)), int(b.get("move_range", 0)), int(b.get("weapon_range", 0)), int(b.get("xp_reward", 0))
		]
		sl.add_theme_font_size_override("font_size", 11)
		sl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
		v.add_child(sl)
		var tel: Label = Label.new()
		tel.text = "Telegraphed Signature: %s (%s AoE)" % [str(b.get("telegraph_name", "")), str(b.get("telegraph_shape", "")).to_upper()]
		tel.add_theme_font_size_override("font_size", 12)
		tel.add_theme_color_override("font_color", GothicStyle.IVORY)
		v.add_child(tel)

	_content_vbox.add_child(GothicStyle.make_section_title("XENOS & HERETIC FORCES", 14, GothicStyle.GOLD))
	var grid: GridContainer = GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 10)
	grid.add_theme_constant_override("v_separation", 10)
	_content_vbox.add_child(grid)
	for t: Dictionary in troops:
		var ec: PanelContainer = _make_entry_card(
			str(t.get("name", "")),
			"HP %d • ARM %d • DMG %d • MOV %d • RNG %d\nAttack: %s • Reward: +%d XP" % [
				int(t.get("max_hp", 0)), int(t.get("armor", 0)), int(t.get("base_damage", 0)),
				int(t.get("move_range", 0)), int(t.get("weapon_range", 0)),
				str(t.get("telegraph_name", "")), int(t.get("xp_reward", 0))
			],
			t.get("accent", GothicStyle.AMBER),
			str(t.get("faction", "")).to_upper()
		)
		ec.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		grid.add_child(ec)


func _populate_tactics() -> void:
	_content_vbox.add_child(_make_entry_card(
		"3D HIGH GROUND ADVANTAGE",
		"Holding elevated ridges, cathedral steps, and citadel daises grants massive superiority:\n• +15% Damage Dealt\n• +10% Critical Hit Chance\n• +1 Weapon & Skill Range\n• +5% Hit Chance\nAdjacent tiles may only be traversed when elevation differs by at most 1 vertical step.",
		GothicStyle.GOLD_BRIGHT,
		"3D ELEVATION"
	))
	var gd: Node = _get_gd()
	if gd != null:
		var entries: Array = gd.call("get_codex_entries")
		for e_var: Variant in entries:
			if e_var is Dictionary:
				var e: Dictionary = e_var as Dictionary
				if str(e.get("category", "")) == "Tactics" and str(e.get("id", "")) != "high_ground_3d":
					_content_vbox.add_child(_make_entry_card(
						str(e.get("title", "")),
						str(e.get("body", "")),
						GothicStyle.CYAN,
						"TACTIC"
					))

	_content_vbox.add_child(GothicStyle.make_section_title("KEYBOARD & 3D CAMERA CONTROLS", 14, GothicStyle.GOLD))
	var controls_panel: PanelContainer = PanelContainer.new()
	controls_panel.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.88, GothicStyle.GOLD_DARK, 1, 4, Color(0.05, 0.07, 0.08)))
	_content_vbox.add_child(controls_panel)
	var cg: GridContainer = GridContainer.new()
	cg.columns = 2
	cg.add_theme_constant_override("h_separation", 24)
	cg.add_theme_constant_override("v_separation", 6)
	controls_panel.add_child(cg)

	var pairs: Array[Array] = [
		["Left Click", "Select Hero / Move / Attack / Cast Skill"],
		["Right Drag / Z, X", "Orbit 3D Tabletop Camera (Yaw & Pitch)"],
		["Middle Drag / WASD", "Pan Camera Across Battlefield"],
		["Mouse Wheel", "Zoom Camera In / Out"],
		["1 – 4", "Select Active Squad Marine"],
		["Tab", "Cycle Next Ready Hero"],
		["M / F / O", "Move Mode / Basic Attack / Overwatch"],
		["Q / E / R", "Trigger Signature Skills 1–3"],
		["B", "Plant Melta Bomb"],
		["Space", "End Squad Turn"],
		["Esc", "Cancel Targeting / Pause Menu"],
		["C / Home  /  H", "Reset Overview Camera / Toggle Help"]
	]
	for p: Array in pairs:
		var k: Label = Label.new()
		k.text = str(p[0])
		k.add_theme_font_size_override("font_size", 12)
		k.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
		cg.add_child(k)
		var v: Label = Label.new()
		v.text = str(p[1])
		v.add_theme_font_size_override("font_size", 12)
		v.add_theme_color_override("font_color", GothicStyle.IVORY)
		cg.add_child(v)


func _unhandled_input(event: InputEvent) -> void:
	if not visible or (_cs_director != null and _cs_director.is_playing):
		return
	if event is InputEventKey and (event as InputEventKey).pressed and (event as InputEventKey).keycode == KEY_ESCAPE:
		get_viewport().set_input_as_handled()
		close()
