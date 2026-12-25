class_name ArmoryPanel
extends CanvasLayer

signal closed

const SLOT_ORDER: Array[String] = ["weapon", "armor", "wargear"]
const SLOT_LABELS: Dictionary = {
	"weapon": "WEAPONS",
	"armor": "ARMOR",
	"wargear": "WARGEAR"
}

var _selected_hero_id: String = "azrael_varro"
var _selected_slot: String = "weapon"

var _rp_label: Label
var _hero_list_vbox: VBoxContainer
var _center_vbox: VBoxContainer
var _relic_list_vbox: VBoxContainer
var _tab_buttons: Dictionary = {}
var _feedback_label: Label


func _init() -> void:
	layer = 45
	visible = false


func _ready() -> void:
	_build_ui()
	_connect_signals()


func _connect_signals() -> void:
	var cm: Node = _get_cm()
	if cm != null and cm.has_signal("campaign_changed"):
		if not cm.campaign_changed.is_connected(_refresh_all):
			cm.campaign_changed.connect(_refresh_all)


func open(initial_hero_id: String = "") -> void:
	if not initial_hero_id.is_empty():
		_selected_hero_id = initial_hero_id
	_refresh_all()
	visible = true


func close() -> void:
	GothicStyle.play_click_safe(self)
	visible = false
	closed.emit()


func _get_gd() -> Node:
	if is_inside_tree() and has_node("/root/GameData"):
		return get_node("/root/GameData")
	return null


func _get_cm() -> Node:
	if is_inside_tree() and has_node("/root/CampaignManager"):
		return get_node("/root/CampaignManager")
	return null


func _build_ui() -> void:
	var backdrop: ColorRect = ColorRect.new()
	backdrop.set_anchors_preset(Control.PRESET_FULL_RECT)
	backdrop.color = Color(0.01, 0.02, 0.03, 0.80)
	add_child(backdrop)

	var margin: MarginContainer = MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 42)
	margin.add_theme_constant_override("margin_right", 42)
	margin.add_theme_constant_override("margin_top", 30)
	margin.add_theme_constant_override("margin_bottom", 30)
	add_child(margin)

	var frame: PanelContainer = PanelContainer.new()
	frame.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.95, GothicStyle.GOLD, 2, 6))
	margin.add_child(frame)

	var root: VBoxContainer = VBoxContainer.new()
	root.add_theme_constant_override("separation", 10)
	frame.add_child(root)

	# Header
	var header: HBoxContainer = HBoxContainer.new()
	header.add_theme_constant_override("separation", 14)
	root.add_child(header)

	var title_box: VBoxContainer = VBoxContainer.new()
	title_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(title_box)
	title_box.add_child(GothicStyle.make_section_title("RELIC ARMORY OF THE ROCK", 22, GothicStyle.GOLD_BRIGHT))
	var sub: Label = Label.new()
	sub.text = "EQUIP ARTIFICER WARGEAR • UNIQUE CHAPTER RELICS FORGE HEROES INTO LEGENDS"
	sub.add_theme_font_size_override("font_size", 11)
	sub.add_theme_color_override("font_color", GothicStyle.MUTED)
	title_box.add_child(sub)

	var rp_panel: PanelContainer = PanelContainer.new()
	rp_panel.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.92, GothicStyle.GOLD, 1, 4, Color(0.11, 0.10, 0.05)))
	header.add_child(rp_panel)
	_rp_label = Label.new()
	_rp_label.text = "120 RP"
	_rp_label.add_theme_font_size_override("font_size", 16)
	_rp_label.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	rp_panel.add_child(_rp_label)

	var close_btn: Button = Button.new()
	close_btn.text = "CLOSE"
	close_btn.custom_minimum_size = Vector2(96, 36)
	GothicStyle.apply_button_theme(close_btn, false, true, 12)
	close_btn.pressed.connect(close)
	header.add_child(close_btn)

	root.add_child(GothicStyle.make_divider(GothicStyle.GOLD_DARK, 1))

	# 3-Column body
	var columns: HBoxContainer = HBoxContainer.new()
	columns.size_flags_vertical = Control.SIZE_EXPAND_FILL
	columns.add_theme_constant_override("separation", 14)
	root.add_child(columns)

	# LEFT COLUMN: Hero Roster
	var left_panel: PanelContainer = PanelContainer.new()
	left_panel.custom_minimum_size = Vector2(280, 0)
	left_panel.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.75, GothicStyle.GOLD_DARK, 1, 4, Color(0.04, 0.05, 0.06)))
	columns.add_child(left_panel)

	var left_vbox: VBoxContainer = VBoxContainer.new()
	left_vbox.add_theme_constant_override("separation", 8)
	left_panel.add_child(left_vbox)
	left_vbox.add_child(GothicStyle.make_section_title("INNER CIRCLE & SQUAD ROSTER", 11, GothicStyle.GOLD))

	var left_scroll: ScrollContainer = ScrollContainer.new()
	left_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	left_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	left_vbox.add_child(left_scroll)

	_hero_list_vbox = VBoxContainer.new()
	_hero_list_vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_hero_list_vbox.add_theme_constant_override("separation", 6)
	left_scroll.add_child(_hero_list_vbox)

	# CENTER COLUMN: Selected Hero Dossier
	var center_panel: PanelContainer = PanelContainer.new()
	center_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	center_panel.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.72, GothicStyle.GOLD_DARK, 1, 4, Color(0.04, 0.06, 0.05)))
	columns.add_child(center_panel)

	var center_scroll: ScrollContainer = ScrollContainer.new()
	center_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	center_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	center_panel.add_child(center_scroll)

	_center_vbox = VBoxContainer.new()
	_center_vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_center_vbox.add_theme_constant_override("separation", 10)
	center_scroll.add_child(_center_vbox)

	# RIGHT COLUMN: Relic Vault
	var right_panel: PanelContainer = PanelContainer.new()
	right_panel.custom_minimum_size = Vector2(360, 0)
	right_panel.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.75, GothicStyle.GOLD_DARK, 1, 4, Color(0.04, 0.05, 0.06)))
	columns.add_child(right_panel)

	var right_vbox: VBoxContainer = VBoxContainer.new()
	right_vbox.add_theme_constant_override("separation", 8)
	right_panel.add_child(right_vbox)
	right_vbox.add_child(GothicStyle.make_section_title("RELIC VAULT", 12, GothicStyle.GOLD))

	var tab_row: HBoxContainer = HBoxContainer.new()
	tab_row.add_theme_constant_override("separation", 6)
	right_vbox.add_child(tab_row)
	for slot: String in SLOT_ORDER:
		var tb: Button = Button.new()
		tb.text = str(SLOT_LABELS[slot])
		tb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tb.custom_minimum_size = Vector2(0, 32)
		GothicStyle.apply_button_theme(tb, slot == _selected_slot, false, 11)
		tb.pressed.connect(_on_slot_tab_pressed.bind(slot))
		tab_row.add_child(tb)
		_tab_buttons[slot] = tb

	var right_scroll: ScrollContainer = ScrollContainer.new()
	right_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	right_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	right_vbox.add_child(right_scroll)

	_relic_list_vbox = VBoxContainer.new()
	_relic_list_vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_relic_list_vbox.add_theme_constant_override("separation", 8)
	right_scroll.add_child(_relic_list_vbox)

	_feedback_label = Label.new()
	_feedback_label.text = ""
	_feedback_label.add_theme_font_size_override("font_size", 11)
	_feedback_label.add_theme_color_override("font_color", GothicStyle.EMERALD_BRIGHT.lightened(0.3))
	_feedback_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	right_vbox.add_child(_feedback_label)


func _on_slot_tab_pressed(slot: String) -> void:
	GothicStyle.play_click_safe(self)
	_selected_slot = slot
	_refresh_relic_vault()


func _refresh_all() -> void:
	if _hero_list_vbox == null:
		return
	var cm: Node = _get_cm()
	var rp: int = int(cm.get("requisition_points")) if cm != null else 0
	_rp_label.text = "%d RP" % rp
	_refresh_hero_list()
	_refresh_hero_detail()
	_refresh_relic_vault()


func _clear_children(container: Node) -> void:
	for child: Node in container.get_children():
		child.queue_free()


func _get_next_rank_xp(rank: int) -> int:
	match rank:
		1: return 100
		2: return 250
		3: return 450
		4: return 700
		_: return 700


func _refresh_hero_list() -> void:
	_clear_children(_hero_list_vbox)
	var gd: Node = _get_gd()
	var cm: Node = _get_cm()
	if gd == null:
		return
	var heroes: Array = gd.call("get_heroes")
	for h_var: Variant in heroes:
		if not (h_var is Dictionary):
			continue
		var base_h: Dictionary = h_var as Dictionary
		var hid: String = str(base_h.get("id", ""))
		var eff: Dictionary = cm.call("get_hero_effective_stats", hid) if cm != null else base_h
		var is_sel: bool = (hid == _selected_hero_id)

		var card: PanelContainer = PanelContainer.new()
		var border_col: Color = GothicStyle.GOLD_BRIGHT if is_sel else GothicStyle.GOLD_DARK
		var bg_col: Color = Color(0.09, 0.22, 0.14) if is_sel else Color(0.06, 0.08, 0.09)
		card.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.92, border_col, 2 if is_sel else 1, 4, bg_col))
		card.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		card.gui_input.connect(func(ev: InputEvent) -> void:
			if ev is InputEventMouseButton and (ev as InputEventMouseButton).pressed and (ev as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
				GothicStyle.play_click_safe(self)
				_selected_hero_id = hid
				_feedback_label.text = ""
				_refresh_all()
		)
		_hero_list_vbox.add_child(card)

		var row: HBoxContainer = HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		card.add_child(row)

		var tex_rect: TextureRect = TextureRect.new()
		tex_rect.custom_minimum_size = Vector2(54, 54)
		tex_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tex_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		tex_rect.texture = GothicStyle.load_texture_safe(str(base_h.get("portrait", "")))
		tex_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
		row.add_child(tex_rect)

		var info: VBoxContainer = VBoxContainer.new()
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		info.add_theme_constant_override("separation", 2)
		info.mouse_filter = Control.MOUSE_FILTER_IGNORE
		row.add_child(info)

		var name_lbl: Label = Label.new()
		name_lbl.text = str(base_h.get("name", ""))
		name_lbl.add_theme_font_size_override("font_size", 13)
		name_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT if is_sel else GothicStyle.IVORY)
		name_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		info.add_child(name_lbl)

		var wing: String = str(base_h.get("wing", "greenwing"))
		var rank: int = int(eff.get("rank", 1))
		var xp: int = int(eff.get("xp", 0))
		var badge_row: HBoxContainer = HBoxContainer.new()
		badge_row.add_theme_constant_override("separation", 6)
		badge_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		info.add_child(badge_row)
		var wing_badge: PanelContainer = GothicStyle.make_badge_label(GothicStyle.get_wing_label(wing), GothicStyle.get_wing_color(wing), 9)
		wing_badge.mouse_filter = Control.MOUSE_FILTER_IGNORE
		badge_row.add_child(wing_badge)
		var rk_lbl: Label = Label.new()
		rk_lbl.text = "RK %d" % rank
		rk_lbl.add_theme_font_size_override("font_size", 10)
		rk_lbl.add_theme_color_override("font_color", GothicStyle.GOLD)
		rk_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		badge_row.add_child(rk_lbl)

		var bar: ProgressBar = ProgressBar.new()
		bar.custom_minimum_size = Vector2(0, 6)
		bar.show_percentage = false
		bar.max_value = float(_get_next_rank_xp(rank))
		bar.value = float(mini(xp, _get_next_rank_xp(rank)))
		bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var bg_sb: StyleBoxFlat = StyleBoxFlat.new()
		bg_sb.bg_color = Color(0.08, 0.10, 0.12)
		bg_sb.set_corner_radius_all(2)
		var fg_sb: StyleBoxFlat = StyleBoxFlat.new()
		fg_sb.bg_color = GothicStyle.GOLD
		fg_sb.set_corner_radius_all(2)
		bar.add_theme_stylebox_override("background", bg_sb)
		bar.add_theme_stylebox_override("fill", fg_sb)
		info.add_child(bar)


func _refresh_hero_detail() -> void:
	_clear_children(_center_vbox)
	var gd: Node = _get_gd()
	var cm: Node = _get_cm()
	if gd == null:
		return
	var base: Dictionary = gd.call("get_hero", _selected_hero_id)
	if base.is_empty():
		return
	var eff: Dictionary = cm.call("get_hero_effective_stats", _selected_hero_id) if cm != null else base

	# Top hero card
	var top_row: HBoxContainer = HBoxContainer.new()
	top_row.add_theme_constant_override("separation", 16)
	_center_vbox.add_child(top_row)

	var p_frame: PanelContainer = PanelContainer.new()
	p_frame.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.95, GothicStyle.GOLD, 2, 4, Color(0.04, 0.05, 0.06)))
	top_row.add_child(p_frame)
	var portrait: TextureRect = TextureRect.new()
	portrait.custom_minimum_size = Vector2(150, 175)
	portrait.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	portrait.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	portrait.texture = GothicStyle.load_texture_safe(str(base.get("portrait", "")))
	p_frame.add_child(portrait)

	var meta: VBoxContainer = VBoxContainer.new()
	meta.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	meta.add_theme_constant_override("separation", 6)
	top_row.add_child(meta)

	var wing: String = str(base.get("wing", "greenwing"))
	var h_title: Label = GothicStyle.make_section_title(str(base.get("name", "")).to_upper(), 22, GothicStyle.GOLD_BRIGHT)
	meta.add_child(h_title)
	var role_lbl: Label = Label.new()
	role_lbl.text = str(base.get("title", ""))
	role_lbl.add_theme_font_size_override("font_size", 13)
	role_lbl.add_theme_color_override("font_color", GothicStyle.IVORY)
	meta.add_child(role_lbl)

	var badge_row: HBoxContainer = HBoxContainer.new()
	badge_row.add_theme_constant_override("separation", 8)
	meta.add_child(badge_row)
	badge_row.add_child(GothicStyle.make_badge_label(GothicStyle.get_wing_label(wing), GothicStyle.get_wing_color(wing), 10))
	badge_row.add_child(GothicStyle.make_badge_label("RANK %d • %d XP" % [int(eff.get("rank", 1)), int(eff.get("xp", 0))], GothicStyle.GOLD, 10))

	var lore_lbl: Label = Label.new()
	lore_lbl.text = str(base.get("lore", ""))
	lore_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	lore_lbl.add_theme_font_size_override("font_size", 12)
	lore_lbl.add_theme_color_override("font_color", GothicStyle.MUTED)
	meta.add_child(lore_lbl)

	# Equipped relics summary
	var eq_row: HBoxContainer = HBoxContainer.new()
	eq_row.add_theme_constant_override("separation", 6)
	meta.add_child(eq_row)
	var eq_map: Dictionary = {
		"weapon": str(eff.get("weapon", "")),
		"armor": str(eff.get("armor_relic", "")),
		"wargear": str(eff.get("wargear", ""))
	}
	for slot: String in SLOT_ORDER:
		var rid: String = str(eq_map[slot])
		var r_name: String = "Empty"
		if not rid.is_empty():
			var r_info: Dictionary = gd.call("get_relic", rid)
			r_name = str(r_info.get("name", rid))
		var sp: PanelContainer = PanelContainer.new()
		sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		sp.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.85, GothicStyle.GOLD if not rid.is_empty() else GothicStyle.GOLD_DARK, 1, 3, Color(0.06, 0.08, 0.07)))
		eq_row.add_child(sp)
		var sv: VBoxContainer = VBoxContainer.new()
		sv.add_theme_constant_override("separation", 1)
		sp.add_child(sv)
		var sk: Label = Label.new()
		sk.text = slot.to_upper()
		sk.add_theme_font_size_override("font_size", 9)
		sk.add_theme_color_override("font_color", GothicStyle.GOLD_DARK.lightened(0.35))
		sv.add_child(sk)
		var sn: Label = Label.new()
		sn.text = r_name
		sn.clip_text = true
		sn.add_theme_font_size_override("font_size", 11)
		sn.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT if not rid.is_empty() else GothicStyle.MUTED)
		sv.add_child(sn)

	_center_vbox.add_child(GothicStyle.make_divider(GothicStyle.GOLD_DARK, 1))

	# Effective stats grid with green bonuses
	_center_vbox.add_child(GothicStyle.make_section_title("EFFECTIVE COMBAT TELEMETRY", 12, GothicStyle.GOLD))
	var stat_grid: GridContainer = GridContainer.new()
	stat_grid.columns = 3
	stat_grid.add_theme_constant_override("h_separation", 10)
	stat_grid.add_theme_constant_override("v_separation", 8)
	_center_vbox.add_child(stat_grid)

	_add_stat_tile(stat_grid, "MAX HP", int(eff.get("max_hp", 0)), int(eff.get("max_hp", 0)) - int(base.get("max_hp", 0)), "")
	_add_stat_tile(stat_grid, "ARMOR", int(eff.get("armor", 0)), int(eff.get("armor", 0)) - int(base.get("armor", 0)), "")
	_add_stat_tile(stat_grid, "DAMAGE", int(eff.get("base_damage", 0)), int(eff.get("base_damage", 0)) - int(base.get("base_damage", 0)), "")
	_add_stat_tile(stat_grid, "CRIT", int(eff.get("crit_chance", 0)), int(eff.get("crit_chance", 0)) - int(base.get("crit_chance", 0)), "%")
	_add_stat_tile(stat_grid, "MOVE", int(eff.get("move_range", 0)), int(eff.get("move_range", 0)) - int(base.get("move_range", 0)), "")
	_add_stat_tile(stat_grid, "RANGE", int(eff.get("weapon_range", 0)), int(eff.get("weapon_range", 0)) - int(base.get("weapon_range", 0)), "")

	# Passive ability
	var pas_panel: PanelContainer = PanelContainer.new()
	pas_panel.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.84, GothicStyle.EMERALD_BRIGHT, 1, 4, Color(0.05, 0.12, 0.08)))
	_center_vbox.add_child(pas_panel)
	var pas_v: VBoxContainer = VBoxContainer.new()
	pas_v.add_theme_constant_override("separation", 2)
	pas_panel.add_child(pas_v)
	pas_v.add_child(GothicStyle.make_section_title("PASSIVE • %s" % str(base.get("passive_name", "")).to_upper(), 11, Color(0.46, 0.96, 0.64)))
	var pas_desc: Label = Label.new()
	pas_desc.text = str(base.get("passive_desc", ""))
	pas_desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	pas_desc.add_theme_font_size_override("font_size", 12)
	pas_desc.add_theme_color_override("font_color", GothicStyle.IVORY)
	pas_v.add_child(pas_desc)

	# Signature Skills
	_center_vbox.add_child(GothicStyle.make_section_title("SIGNATURE ABILITIES", 12, GothicStyle.GOLD))
	var skills_arr: Array = base.get("skills", [])
	for sk_var: Variant in skills_arr:
		if not (sk_var is Dictionary):
			continue
		var sk: Dictionary = sk_var as Dictionary
		var sc: Color = sk.get("color", GothicStyle.GOLD)
		var sp2: PanelContainer = PanelContainer.new()
		sp2.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.82, Color(sc.r, sc.g, sc.b, 0.72), 1, 4, Color(0.06, 0.07, 0.09)))
		_center_vbox.add_child(sp2)
		var sv2: VBoxContainer = VBoxContainer.new()
		sv2.add_theme_constant_override("separation", 3)
		sp2.add_child(sv2)
		var sh: HBoxContainer = HBoxContainer.new()
		sh.add_theme_constant_override("separation", 8)
		sv2.add_child(sh)
		var sk_title: Label = Label.new()
		sk_title.text = "[%s] %s" % [str(sk.get("hotkey", "")), str(sk.get("name", ""))]
		sk_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		sk_title.add_theme_font_size_override("font_size", 13)
		sk_title.add_theme_color_override("font_color", sc.lightened(0.28))
		sh.add_child(sk_title)
		var meta_txt: String = "%d AP" % int(sk.get("ap_cost", 1))
		if int(sk.get("cp_cost", 0)) > 0:
			meta_txt += " • %d CP" % int(sk.get("cp_cost", 0))
		meta_txt += " • CD %dt" % int(sk.get("cooldown", 1))
		if int(sk.get("range", 0)) > 0:
			meta_txt += " • RNG %d" % int(sk.get("range", 0))
		var sm: Label = Label.new()
		sm.text = meta_txt
		sm.add_theme_font_size_override("font_size", 11)
		sm.add_theme_color_override("font_color", GothicStyle.GOLD)
		sh.add_child(sm)
		var sd: Label = Label.new()
		sd.text = str(sk.get("description", ""))
		sd.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		sd.add_theme_font_size_override("font_size", 11)
		sd.add_theme_color_override("font_color", GothicStyle.MUTED.lightened(0.18))
		sv2.add_child(sd)


func _add_stat_tile(grid: GridContainer, label_text: String, total_val: int, bonus_val: int, suffix: String) -> void:
	var p: PanelContainer = PanelContainer.new()
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.84, GothicStyle.GOLD_DARK, 1, 3, Color(0.06, 0.08, 0.09)))
	grid.add_child(p)
	var v: VBoxContainer = VBoxContainer.new()
	v.add_theme_constant_override("separation", 1)
	p.add_child(v)
	var lbl: Label = Label.new()
	lbl.text = label_text
	lbl.add_theme_font_size_override("font_size", 10)
	lbl.add_theme_color_override("font_color", GothicStyle.MUTED)
	v.add_child(lbl)
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 6)
	v.add_child(row)
	var val_lbl: Label = Label.new()
	val_lbl.text = "%d%s" % [total_val, suffix]
	val_lbl.add_theme_font_size_override("font_size", 18)
	val_lbl.add_theme_color_override("font_color", GothicStyle.IVORY)
	row.add_child(val_lbl)
	if bonus_val > 0:
		var b_lbl: Label = Label.new()
		b_lbl.text = "(+%d%s)" % [bonus_val, suffix]
		b_lbl.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		b_lbl.add_theme_font_size_override("font_size", 11)
		b_lbl.add_theme_color_override("font_color", Color(0.36, 0.96, 0.56))
		row.add_child(b_lbl)


func _refresh_relic_vault() -> void:
	for slot: String in SLOT_ORDER:
		if _tab_buttons.has(slot):
			GothicStyle.apply_button_theme(_tab_buttons[slot] as Button, slot == _selected_slot, false, 11)

	_clear_children(_relic_list_vbox)
	var gd: Node = _get_gd()
	var cm: Node = _get_cm()
	if gd == null or cm == null:
		return

	var rp: int = int(cm.get("requisition_points"))
	var unlocked: Array = cm.get("unlocked_relic_ids") as Array if cm.get("unlocked_relic_ids") is Array else []
	var hero_prog: Dictionary = cm.get("hero_progress") as Dictionary if cm.get("hero_progress") is Dictionary else {}
	var cur_prog: Dictionary = hero_prog.get(_selected_hero_id, {}) as Dictionary
	var equipped_id_here: String = str(cur_prog.get(_selected_slot, ""))

	var relics: Array = gd.call("get_relics")
	for r_var: Variant in relics:
		if not (r_var is Dictionary):
			continue
		var relic: Dictionary = r_var as Dictionary
		if str(relic.get("slot", "")) != _selected_slot:
			continue

		var rid: String = str(relic.get("id", ""))
		var cost: int = int(relic.get("cost", 0))
		var is_unlocked: bool = unlocked.has(rid)
		var is_equipped_here: bool = (rid == equipped_id_here)

		# Check if equipped by another hero
		var holder_name: String = ""
		for oh_var: Variant in hero_prog.keys():
			var oh_id: String = str(oh_var)
			if oh_id == _selected_hero_id:
				continue
			var op: Dictionary = hero_prog[oh_id] as Dictionary
			if str(op.get(_selected_slot, "")) == rid:
				var h_info: Dictionary = gd.call("get_hero", oh_id)
				holder_name = str(h_info.get("name", oh_id))
				break

		var border_col: Color = GothicStyle.GOLD_BRIGHT if is_equipped_here else (GothicStyle.EMERALD_BRIGHT if is_unlocked else GothicStyle.GOLD_DARK)
		var card: PanelContainer = PanelContainer.new()
		card.add_theme_stylebox_override("panel", GothicStyle.make_panel_style(0.90, border_col, 2 if is_equipped_here else 1, 4, Color(0.06, 0.08, 0.08)))
		_relic_list_vbox.add_child(card)

		var cv: VBoxContainer = VBoxContainer.new()
		cv.add_theme_constant_override("separation", 5)
		card.add_child(cv)

		var ch: HBoxContainer = HBoxContainer.new()
		ch.add_theme_constant_override("separation", 8)
		cv.add_child(ch)
		var r_name: Label = Label.new()
		r_name.text = str(relic.get("name", ""))
		r_name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		r_name.add_theme_font_size_override("font_size", 13)
		r_name.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT if is_equipped_here else GothicStyle.IVORY)
		ch.add_child(r_name)

		if is_equipped_here:
			ch.add_child(GothicStyle.make_badge_label("EQUIPPED", GothicStyle.EMERALD_BRIGHT, 9))
		elif is_unlocked:
			ch.add_child(GothicStyle.make_badge_label("OWNED", GothicStyle.GOLD, 9))
		else:
			ch.add_child(GothicStyle.make_badge_label("%d RP" % cost, GothicStyle.AMBER if rp >= cost else GothicStyle.CRIMSON, 9))

		var desc: Label = Label.new()
		desc.text = str(relic.get("desc", ""))
		desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		desc.add_theme_font_size_override("font_size", 11)
		desc.add_theme_color_override("font_color", Color(0.46, 0.94, 0.62))
		cv.add_child(desc)

		if not holder_name.is_empty():
			var hl: Label = Label.new()
			hl.text = "Currently held by %s (equipping transfers)" % holder_name
			hl.add_theme_font_size_override("font_size", 10)
			hl.add_theme_color_override("font_color", GothicStyle.AMBER)
			cv.add_child(hl)

		var action_btn: Button = Button.new()
		action_btn.custom_minimum_size = Vector2(0, 30)
		if is_equipped_here:
			action_btn.text = "EQUIPPED ON THIS HERO"
			action_btn.disabled = true
			GothicStyle.apply_button_theme(action_btn, true, false, 11)
		elif is_unlocked:
			action_btn.text = "EQUIP RELIC"
			GothicStyle.apply_button_theme(action_btn, true, false, 11)
			action_btn.pressed.connect(_on_equip_relic.bind(rid, str(relic.get("name", ""))))
		else:
			action_btn.text = "UNLOCK & EQUIP (%d RP)" % cost
			action_btn.disabled = rp < cost
			GothicStyle.apply_button_theme(action_btn, rp >= cost, false, 11)
			action_btn.pressed.connect(_on_buy_relic.bind(rid, str(relic.get("name", ""))))
		cv.add_child(action_btn)


func _on_buy_relic(relic_id: String, relic_name: String) -> void:
	var cm: Node = _get_cm()
	if cm == null:
		return
	var ok: bool = bool(cm.call("buy_and_equip_relic", _selected_hero_id, relic_id))
	if ok:
		GothicStyle.play_click_safe(self)
		_feedback_label.text = "Unlocked & equipped %s." % relic_name
		_feedback_label.add_theme_color_override("font_color", Color(0.45, 0.96, 0.62))
	else:
		_feedback_label.text = "Insufficient Requisition Points!"
		_feedback_label.add_theme_color_override("font_color", GothicStyle.CRIMSON)
	_refresh_all()


func _on_equip_relic(relic_id: String, relic_name: String) -> void:
	var cm: Node = _get_cm()
	if cm == null:
		return
	if bool(cm.call("equip_relic", _selected_hero_id, relic_id)):
		GothicStyle.play_click_safe(self)
		_feedback_label.text = "Equipped %s." % relic_name
		_feedback_label.add_theme_color_override("font_color", Color(0.45, 0.96, 0.62))
	_refresh_all()


func _unhandled_input(event: InputEvent) -> void:
	if visible and event is InputEventKey and (event as InputEventKey).pressed and (event as InputEventKey).keycode == KEY_ESCAPE:
		get_viewport().set_input_as_handled()
		close()
