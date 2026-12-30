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
var _hovered_relic: Dictionary = {}

var _rp_label: Label
var _hero_list_vbox: VBoxContainer
var _center_vbox: VBoxContainer
var _stat_grid_ref: GridContainer = null
var _relic_list_vbox: VBoxContainer
var _tab_buttons: Dictionary = {}
var _feedback_label: Label

# Live 3D Turntable state
var _vp_container: SubViewportContainer = null
var _sub_vp: SubViewport = null
var _turntable_pivot: Node3D = null
var _turntable_model_hero_id: String = ""
var _turntable_dragging: bool = false
var _turntable_last_x: float = 0.0
var _turntable_yaw: float = 0.25


func _init() -> void:
	layer = 45
	visible = false


func _ready() -> void:
	_build_ui()
	_connect_signals()


func _process(dt: float) -> void:
	if not visible or _turntable_pivot == null:
		return
	if not _turntable_dragging:
		_turntable_yaw += dt * 0.48
	_turntable_pivot.rotation.y = _turntable_yaw


func _connect_signals() -> void:
	var cm: Node = _get_cm()
	if cm != null and cm.has_signal("campaign_changed"):
		if not cm.campaign_changed.is_connected(_refresh_all):
			cm.campaign_changed.connect(_refresh_all)


func open(initial_hero_id: String = "") -> void:
	if not initial_hero_id.is_empty():
		_selected_hero_id = initial_hero_id
	_hovered_relic = {}
	visible = true
	_refresh_all()


func close() -> void:
	GothicStyle.play_click_safe(self)
	_hovered_relic = {}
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
	backdrop.color = Color(0.01, 0.025, 0.035, 0.84)
	add_child(backdrop)

	var margin: MarginContainer = MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 36)
	margin.add_theme_constant_override("margin_right", 36)
	margin.add_theme_constant_override("margin_top", 24)
	margin.add_theme_constant_override("margin_bottom", 24)
	add_child(margin)

	var frame: PanelContainer = PanelContainer.new()
	var fsb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, GothicStyle.ICE_CYAN, 0.96, 12, 2)
	fsb.content_margin_left = 18
	fsb.content_margin_right = 18
	fsb.content_margin_top = 14
	fsb.content_margin_bottom = 14
	frame.add_theme_stylebox_override("panel", fsb)
	margin.add_child(frame)

	var root: VBoxContainer = VBoxContainer.new()
	root.add_theme_constant_override("separation", 10)
	frame.add_child(root)

	# Header
	var header: HBoxContainer = HBoxContainer.new()
	header.add_theme_constant_override("separation", 12)
	root.add_child(header)

	var title_box: VBoxContainer = VBoxContainer.new()
	title_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(title_box)
	title_box.add_child(GothicStyle.make_section_title("RELIC ARMORY OF THE ROCK", 22, GothicStyle.GOLD_BRIGHT))
	var sub: Label = Label.new()
	sub.text = "EQUIP ARTIFICER WARGEAR  •  DRAG 3D MINIATURE TO INSPECT 360°"
	sub.add_theme_font_size_override("font_size", 10)
	sub.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
	title_box.add_child(sub)

	var rp_panel: PanelContainer = PanelContainer.new()
	rp_panel.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(Color(0.10, 0.08, 0.03), GothicStyle.GOLD, 0.94, 6, 1))
	header.add_child(rp_panel)
	_rp_label = Label.new()
	_rp_label.text = "120 RP"
	_rp_label.add_theme_font_override("font", GothicStyle.get_header_font())
	_rp_label.add_theme_font_size_override("font_size", 15)
	_rp_label.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	rp_panel.add_child(_rp_label)

	var close_btn: Button = Button.new()
	close_btn.text = "CLOSE"
	close_btn.custom_minimum_size = Vector2(96, 36)
	GothicStyle.apply_chamfer_button_theme(close_btn, false, true, 11)
	close_btn.pressed.connect(close)
	header.add_child(close_btn)

	root.add_child(GothicStyle.make_divider(GothicStyle.ICE_CYAN, 1))

	# 3-Column body
	var columns: HBoxContainer = HBoxContainer.new()
	columns.size_flags_vertical = Control.SIZE_EXPAND_FILL
	columns.add_theme_constant_override("separation", 14)
	root.add_child(columns)

	# LEFT COLUMN: Hero Roster
	var left_panel: PanelContainer = PanelContainer.new()
	left_panel.custom_minimum_size = Vector2(276, 0)
	left_panel.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(Color(0.025, 0.055, 0.075), GothicStyle.ICE_CYAN, 0.86, 8, 1))
	columns.add_child(left_panel)

	var left_vbox: VBoxContainer = VBoxContainer.new()
	left_vbox.add_theme_constant_override("separation", 8)
	left_panel.add_child(left_vbox)
	left_vbox.add_child(GothicStyle.make_section_title("SQUAD ROSTER", 11, GothicStyle.ICE_CYAN_BRIGHT))

	var left_scroll: ScrollContainer = ScrollContainer.new()
	left_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	left_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	left_vbox.add_child(left_scroll)

	_hero_list_vbox = VBoxContainer.new()
	_hero_list_vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_hero_list_vbox.add_theme_constant_override("separation", 6)
	left_scroll.add_child(_hero_list_vbox)

	# CENTER COLUMN: Live 3D Turntable + Hero Dossier
	var center_panel: PanelContainer = PanelContainer.new()
	center_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	center_panel.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(Color(0.025, 0.055, 0.072), GothicStyle.ICE_CYAN, 0.84, 8, 1))
	columns.add_child(center_panel)

	var center_main: VBoxContainer = VBoxContainer.new()
	center_main.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	center_main.size_flags_vertical = Control.SIZE_EXPAND_FILL
	center_main.add_theme_constant_override("separation", 8)
	center_panel.add_child(center_main)

	_build_3d_turntable(center_main)

	var center_scroll: ScrollContainer = ScrollContainer.new()
	center_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	center_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	center_main.add_child(center_scroll)

	_center_vbox = VBoxContainer.new()
	_center_vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_center_vbox.add_theme_constant_override("separation", 8)
	center_scroll.add_child(_center_vbox)

	# RIGHT COLUMN: Relic Vault
	var right_panel: PanelContainer = PanelContainer.new()
	right_panel.custom_minimum_size = Vector2(362, 0)
	right_panel.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(Color(0.025, 0.055, 0.075), GothicStyle.ICE_CYAN, 0.86, 8, 1))
	columns.add_child(right_panel)

	var right_vbox: VBoxContainer = VBoxContainer.new()
	right_vbox.add_theme_constant_override("separation", 8)
	right_panel.add_child(right_vbox)
	right_vbox.add_child(GothicStyle.make_section_title("RELIC VAULT  (HOVER TO PREVIEW)", 11, GothicStyle.ICE_CYAN_BRIGHT))

	var tab_row: HBoxContainer = HBoxContainer.new()
	tab_row.add_theme_constant_override("separation", 6)
	right_vbox.add_child(tab_row)
	for slot: String in SLOT_ORDER:
		var tb: Button = Button.new()
		tb.text = str(SLOT_LABELS[slot])
		tb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tb.custom_minimum_size = Vector2(0, 32)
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
	_feedback_label.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
	_feedback_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	right_vbox.add_child(_feedback_label)


func _build_3d_turntable(parent: VBoxContainer) -> void:
	var bay: PanelContainer = PanelContainer.new()
	bay.custom_minimum_size = Vector2(0, 276)
	var bsb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(Color(0.015, 0.032, 0.048), GothicStyle.ICE_CYAN_BRIGHT, 0.96, 10, 2)
	bsb.content_margin_left = 3
	bsb.content_margin_right = 3
	bsb.content_margin_top = 3
	bsb.content_margin_bottom = 3
	bay.add_theme_stylebox_override("panel", bsb)
	parent.add_child(bay)

	_vp_container = SubViewportContainer.new()
	_vp_container.stretch = true
	_vp_container.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_vp_container.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_vp_container.mouse_default_cursor_shape = Control.CURSOR_DRAG
	_vp_container.gui_input.connect(func(ev: InputEvent) -> void:
		if ev is InputEventMouseButton and (ev as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
			var mb: InputEventMouseButton = ev as InputEventMouseButton
			_turntable_dragging = mb.pressed
			_turntable_last_x = mb.position.x
		elif ev is InputEventMouseMotion and _turntable_dragging:
			var mm: InputEventMouseMotion = ev as InputEventMouseMotion
			var dx: float = mm.position.x - _turntable_last_x
			_turntable_last_x = mm.position.x
			_turntable_yaw += dx * 0.014
	)
	bay.add_child(_vp_container)

	_sub_vp = SubViewport.new()
	_sub_vp.own_world_3d = true
	_sub_vp.world_3d = World3D.new()
	_sub_vp.transparent_bg = false
	_sub_vp.msaa_3d = Viewport.MSAA_2X
	_sub_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_vp_container.add_child(_sub_vp)

	var env: Environment = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.012, 0.018, 0.026, 1.0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.24, 0.30, 0.38)
	env.ambient_light_energy = 0.78
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.50
	env.glow_hdr_threshold = 1.12
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	_sub_vp.add_child(we)

	var cam: Camera3D = Camera3D.new()
	cam.fov = 34.0
	_sub_vp.add_child(cam)
	cam.look_at_from_position(Vector3(0.0, 1.62, 5.65), Vector3(0.0, 1.15, 0.0), Vector3.UP)

	var key_l: DirectionalLight3D = DirectionalLight3D.new()
	key_l.light_color = Color(1.0, 0.88, 0.70)
	key_l.light_energy = 1.95
	key_l.rotation_degrees = Vector3(-28.0, 34.0, 0.0)
	_sub_vp.add_child(key_l)

	var rim_l: OmniLight3D = OmniLight3D.new()
	rim_l.light_color = GothicStyle.ICE_CYAN_BRIGHT
	rim_l.light_energy = 3.0
	rim_l.omni_range = 7.5
	rim_l.position = Vector3(-2.0, 2.3, -1.9)
	_sub_vp.add_child(rim_l)

	# Gothic Stone Armory Alcove backdrop (dark obsidian arch, flank pillars & warm braziers)
	var stone_mat: StandardMaterial3D = StandardMaterial3D.new()
	stone_mat.albedo_color = Color(0.065, 0.075, 0.090)
	stone_mat.roughness = 0.84
	stone_mat.metallic = 0.14

	var brass_mat: StandardMaterial3D = StandardMaterial3D.new()
	brass_mat.albedo_color = Color(0.62, 0.48, 0.22)
	brass_mat.metallic = 0.72
	brass_mat.roughness = 0.36

	var back_wall: MeshInstance3D = MeshInstance3D.new()
	var bwm: BoxMesh = BoxMesh.new()
	bwm.size = Vector3(7.6, 5.2, 0.4)
	back_wall.mesh = bwm
	back_wall.material_override = stone_mat
	back_wall.position = Vector3(0.0, 1.9, -2.55)
	_sub_vp.add_child(back_wall)

	var floor_plate: MeshInstance3D = MeshInstance3D.new()
	var fpm: BoxMesh = BoxMesh.new()
	fpm.size = Vector3(7.8, 0.2, 5.2)
	floor_plate.mesh = fpm
	floor_plate.material_override = stone_mat
	floor_plate.position = Vector3(0.0, -0.32, -0.4)
	_sub_vp.add_child(floor_plate)

	var alcove_halo: MeshInstance3D = MeshInstance3D.new()
	var ahm: TorusMesh = TorusMesh.new()
	ahm.inner_radius = 1.62
	ahm.outer_radius = 1.72
	ahm.rings = 48
	alcove_halo.mesh = ahm
	alcove_halo.material_override = brass_mat
	alcove_halo.rotation_degrees = Vector3(90.0, 0.0, 0.0)
	alcove_halo.position = Vector3(0.0, 1.25, -2.28)
	_sub_vp.add_child(alcove_halo)

	for sx: float in [-2.05, 2.05]:
		var pil: MeshInstance3D = MeshInstance3D.new()
		var pim: CylinderMesh = CylinderMesh.new()
		pim.top_radius = 0.24
		pim.bottom_radius = 0.30
		pim.height = 4.8
		pim.radial_segments = 8
		pil.mesh = pim
		pil.material_override = stone_mat
		pil.position = Vector3(sx, 1.9, -1.9)
		_sub_vp.add_child(pil)

		var brazier_l: OmniLight3D = OmniLight3D.new()
		brazier_l.light_color = Color(1.0, 0.54, 0.16)
		brazier_l.light_energy = 2.0
		brazier_l.omni_range = 5.4
		brazier_l.position = Vector3(sx * 0.85, 2.05, -1.2)
		_sub_vp.add_child(brazier_l)

		var flame_orb: MeshInstance3D = MeshInstance3D.new()
		var fom: SphereMesh = SphereMesh.new()
		fom.radius = 0.11
		fom.height = 0.22
		flame_orb.mesh = fom
		var flmat: StandardMaterial3D = StandardMaterial3D.new()
		flmat.albedo_color = Color(1.0, 0.65, 0.20)
		flmat.emission_enabled = true
		flmat.emission = Color(1.0, 0.52, 0.14)
		flmat.emission_energy_multiplier = 3.2
		flmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		flame_orb.material_override = flmat
		flame_orb.position = Vector3(sx * 0.85, 2.05, -1.52)
		_sub_vp.add_child(flame_orb)

	# Dark gothic circular pedestal stage
	var stage: MeshInstance3D = MeshInstance3D.new()
	var scyl: CylinderMesh = CylinderMesh.new()
	scyl.top_radius = 1.18
	scyl.bottom_radius = 1.32
	scyl.height = 0.24
	scyl.radial_segments = 36
	stage.mesh = scyl
	stage.position = Vector3(0.0, -0.12, 0.0)
	var smat: StandardMaterial3D = StandardMaterial3D.new()
	smat.albedo_color = Color(0.07, 0.09, 0.11)
	smat.metallic = 0.45
	smat.roughness = 0.48
	stage.material_override = smat
	_sub_vp.add_child(stage)

	var ring: MeshInstance3D = MeshInstance3D.new()
	var rtor: TorusMesh = TorusMesh.new()
	rtor.inner_radius = 1.16
	rtor.outer_radius = 1.22
	rtor.rings = 40
	ring.mesh = rtor
	ring.position = Vector3(0.0, 0.01, 0.0)
	var rmat: StandardMaterial3D = StandardMaterial3D.new()
	rmat.albedo_color = GothicStyle.ICE_CYAN_BRIGHT
	rmat.emission_enabled = true
	rmat.emission = GothicStyle.ICE_CYAN_BRIGHT
	rmat.emission_energy_multiplier = 1.65
	rmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ring.material_override = rmat
	_sub_vp.add_child(ring)

	_turntable_pivot = Node3D.new()
	_turntable_pivot.name = "TurntablePivot"
	_sub_vp.add_child(_turntable_pivot)


func _refresh_turntable_model(base_hero: Dictionary) -> void:
	if _turntable_pivot == null:
		return
	var hid: String = str(base_hero.get("id", ""))
	if hid == _turntable_model_hero_id and _turntable_pivot.get_child_count() > 0:
		return
	_turntable_model_hero_id = hid
	for c: Node in _turntable_pivot.get_children():
		c.queue_free()

	var rig: Dictionary = UnitMeshBuilder.build_unit(base_hero, true)
	var root_node: Node3D = rig.get("root") as Node3D
	if root_node != null:
		_turntable_pivot.add_child(root_node)
		var sel_ring: MeshInstance3D = rig.get("select_ring") as MeshInstance3D
		if sel_ring != null:
			sel_ring.visible = false
		var ap: AnimationPlayer = rig.get("anim_player") as AnimationPlayer
		var amap: Dictionary = rig.get("anim_map", {}) as Dictionary
		if ap != null and amap.has("idle"):
			var clip: String = str(amap["idle"])
			var anim: Animation = ap.get_animation(clip)
			if anim != null:
				anim.loop_mode = Animation.LOOP_LINEAR
			ap.play(clip)


func _on_slot_tab_pressed(slot: String) -> void:
	GothicStyle.play_click_safe(self)
	_selected_slot = slot
	_hovered_relic = {}
	_refresh_relic_vault()
	_refresh_stat_grid_only()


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
		var border_col: Color = GothicStyle.ICE_CYAN_BRIGHT if is_sel else Color(0.22, 0.44, 0.56)
		var bg_col: Color = Color(0.05, 0.20, 0.28) if is_sel else Color(0.035, 0.068, 0.09)
		card.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(bg_col, border_col, 0.92, 6, 2 if is_sel else 1))
		card.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		card.gui_input.connect(func(ev: InputEvent) -> void:
			if ev is InputEventMouseButton and (ev as InputEventMouseButton).pressed and (ev as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
				GothicStyle.play_click_safe(self)
				_selected_hero_id = hid
				_hovered_relic = {}
				_feedback_label.text = ""
				_refresh_all()
		)
		_hero_list_vbox.add_child(card)

		var row: HBoxContainer = HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		card.add_child(row)

		var tex_rect: TextureRect = TextureRect.new()
		tex_rect.custom_minimum_size = Vector2(50, 50)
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
		name_lbl.text = str(base_h.get("name", "")).to_upper()
		name_lbl.clip_text = true
		name_lbl.add_theme_font_override("font", GothicStyle.get_header_font())
		name_lbl.add_theme_font_size_override("font_size", 11)
		name_lbl.add_theme_color_override("font_color", Color(0.95, 0.99, 1.0) if is_sel else GothicStyle.IVORY)
		name_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		info.add_child(name_lbl)

		var wing: String = str(base_h.get("wing", "greenwing"))
		var rank: int = int(eff.get("rank", 1))
		var xp: int = int(eff.get("xp", 0))
		var badge_row: HBoxContainer = HBoxContainer.new()
		badge_row.add_theme_constant_override("separation", 6)
		badge_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		info.add_child(badge_row)
		var wing_badge: PanelContainer = GothicStyle.make_badge_label(GothicStyle.get_wing_label(wing), GothicStyle.get_wing_color(wing), 8)
		wing_badge.mouse_filter = Control.MOUSE_FILTER_IGNORE
		badge_row.add_child(wing_badge)
		var rk_lbl: Label = Label.new()
		rk_lbl.text = "RK %d" % rank
		rk_lbl.add_theme_font_size_override("font_size", 9)
		rk_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
		rk_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		badge_row.add_child(rk_lbl)

		var bar: ProgressBar = ProgressBar.new()
		bar.custom_minimum_size = Vector2(0, 5)
		bar.show_percentage = false
		bar.max_value = float(_get_next_rank_xp(rank))
		bar.value = float(mini(xp, _get_next_rank_xp(rank)))
		bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var bg_sb: StyleBoxFlat = StyleBoxFlat.new()
		bg_sb.bg_color = Color(0.05, 0.10, 0.13)
		var fg_sb: StyleBoxFlat = StyleBoxFlat.new()
		fg_sb.bg_color = GothicStyle.GOLD_BRIGHT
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

	_refresh_turntable_model(base)

	var wing: String = str(base.get("wing", "greenwing"))
	var hdr: HBoxContainer = HBoxContainer.new()
	hdr.add_theme_constant_override("separation", 10)
	_center_vbox.add_child(hdr)
	var h_title: Label = GothicStyle.make_section_title(str(base.get("name", "")).to_upper(), 18, GothicStyle.GOLD_BRIGHT)
	h_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hdr.add_child(h_title)
	hdr.add_child(GothicStyle.make_badge_label(GothicStyle.get_wing_label(wing), GothicStyle.get_wing_color(wing), 9))
	hdr.add_child(GothicStyle.make_badge_label("RK %d" % int(eff.get("rank", 1)), GothicStyle.ICE_CYAN_BRIGHT, 9))

	var role_lbl: Label = Label.new()
	role_lbl.text = str(base.get("title", ""))
	role_lbl.add_theme_font_size_override("font_size", 11)
	role_lbl.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
	_center_vbox.add_child(role_lbl)

	# Equipped relics strip
	var eq_row: HBoxContainer = HBoxContainer.new()
	eq_row.add_theme_constant_override("separation", 6)
	_center_vbox.add_child(eq_row)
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
		sp.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(Color(0.04, 0.09, 0.12), GothicStyle.GOLD if not rid.is_empty() else Color(0.24, 0.36, 0.44), 0.90, 5, 1))
		eq_row.add_child(sp)
		var sv: VBoxContainer = VBoxContainer.new()
		sv.add_theme_constant_override("separation", 0)
		sp.add_child(sv)
		var sk: Label = Label.new()
		sk.text = slot.to_upper()
		sk.add_theme_font_size_override("font_size", 8)
		sk.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
		sv.add_child(sk)
		var sn: Label = Label.new()
		sn.text = r_name
		sn.clip_text = true
		sn.add_theme_font_size_override("font_size", 10)
		sn.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT if not rid.is_empty() else GothicStyle.MUTED)
		sv.add_child(sn)

	# Effective stats grid with LIVE hover delta preview
	_stat_grid_ref = GridContainer.new()
	_stat_grid_ref.columns = 3
	_stat_grid_ref.add_theme_constant_override("h_separation", 8)
	_stat_grid_ref.add_theme_constant_override("v_separation", 6)
	_center_vbox.add_child(_stat_grid_ref)
	_refresh_stat_grid_only()

	# Passive ability
	var pas_panel: PanelContainer = PanelContainer.new()
	pas_panel.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(Color(0.04, 0.12, 0.09), GothicStyle.EMERALD_BRIGHT, 0.88, 6, 1))
	_center_vbox.add_child(pas_panel)
	var pas_v: VBoxContainer = VBoxContainer.new()
	pas_v.add_theme_constant_override("separation", 2)
	pas_panel.add_child(pas_v)
	pas_v.add_child(GothicStyle.make_section_title("PASSIVE • %s" % str(base.get("passive_name", "")).to_upper(), 10, Color(0.46, 0.96, 0.64)))
	var pas_desc: Label = Label.new()
	pas_desc.text = str(base.get("passive_desc", ""))
	pas_desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	pas_desc.add_theme_font_size_override("font_size", 11)
	pas_desc.add_theme_color_override("font_color", GothicStyle.IVORY)
	pas_v.add_child(pas_desc)

	# Signature Skills summary card (fills lower center dossier with useful tactical intel)
	var skills_arr: Array = base.get("skills", []) as Array
	if not skills_arr.is_empty():
		var sk_panel: PanelContainer = PanelContainer.new()
		sk_panel.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(Color(0.03, 0.075, 0.11), GothicStyle.ICE_CYAN, 0.88, 6, 1))
		_center_vbox.add_child(sk_panel)
		var sk_v: VBoxContainer = VBoxContainer.new()
		sk_v.add_theme_constant_override("separation", 4)
		sk_panel.add_child(sk_v)
		sk_v.add_child(GothicStyle.make_section_title("SIGNATURE SKILLS", 10, GothicStyle.ICE_CYAN_BRIGHT))
		for sk_var: Variant in skills_arr:
			if not (sk_var is Dictionary):
				continue
			var sk: Dictionary = sk_var as Dictionary
			var line: Label = Label.new()
			var cp_c: int = int(sk.get("cp_cost", 0))
			var cost_t: String = "%d CP" % cp_c if cp_c > 0 else "0 CP"
			line.text = "[%s] %s (%s • RNG %d) — %s" % [str(sk.get("hotkey", "")), str(sk.get("name", "")), cost_t, int(sk.get("range", 0)), str(sk.get("description", ""))]
			line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			line.add_theme_font_size_override("font_size", 10)
			line.add_theme_color_override("font_color", Color(0.84, 0.94, 0.98))
			sk_v.add_child(line)


func _refresh_stat_grid_only() -> void:
	if _stat_grid_ref == null or not is_instance_valid(_stat_grid_ref):
		return
	_clear_children(_stat_grid_ref)
	var gd: Node = _get_gd()
	var cm: Node = _get_cm()
	if gd == null:
		return
	var base: Dictionary = gd.call("get_hero", _selected_hero_id)
	if base.is_empty():
		return
	var eff: Dictionary = cm.call("get_hero_effective_stats", _selected_hero_id) if cm != null else base

	# Calculate live hover delta if hovering a relic in the vault
	var cur_slot_key: String = "armor_relic" if _selected_slot == "armor" else _selected_slot
	var cur_rid: String = str(eff.get(cur_slot_key, ""))
	var cur_relic: Dictionary = gd.call("get_relic", cur_rid) if not cur_rid.is_empty() else {}
	var hov_active: bool = (not _hovered_relic.is_empty()) and (str(_hovered_relic.get("id", "")) != cur_rid)

	var defs: Array[Array] = [
		["MAX HP", "max_hp", "hp_bonus", ""],
		["ARMOR", "armor", "armor_bonus", ""],
		["DAMAGE", "base_damage", "damage_bonus", ""],
		["CRIT", "crit_chance", "crit_bonus", "%"],
		["MOVE", "move_range", "move_bonus", ""],
		["RANGE", "weapon_range", "range_bonus", ""]
	]
	for d: Array in defs:
		var lbl_t: String = str(d[0])
		var stat_k: String = str(d[1])
		var bonus_k: String = str(d[2])
		var suf: String = str(d[3])
		var cur_v: int = int(eff.get(stat_k, 0))
		var base_delta: int = cur_v - int(base.get(stat_k, 0))
		var preview_delta: int = 0
		if hov_active:
			preview_delta = int(_hovered_relic.get(bonus_k, 0)) - int(cur_relic.get(bonus_k, 0))
		_add_stat_tile(_stat_grid_ref, lbl_t, cur_v, base_delta, preview_delta, suf)


func _add_stat_tile(grid: GridContainer, label_text: String, total_val: int, bonus_val: int, hover_delta: int, suffix: String) -> void:
	var p: PanelContainer = PanelContainer.new()
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var border: Color = Color(0.28, 0.96, 0.56) if hover_delta > 0 else (GothicStyle.CRIMSON if hover_delta < 0 else Color(0.22, 0.48, 0.60))
	p.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(Color(0.035, 0.08, 0.11), border, 0.90, 5, 1))
	grid.add_child(p)
	var v: VBoxContainer = VBoxContainer.new()
	v.add_theme_constant_override("separation", 0)
	p.add_child(v)
	var lbl: Label = Label.new()
	lbl.text = label_text
	lbl.add_theme_font_size_override("font_size", 9)
	lbl.add_theme_color_override("font_color", Color(0.68, 0.84, 0.90))
	v.add_child(lbl)
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 5)
	v.add_child(row)
	var val_lbl: Label = Label.new()
	val_lbl.text = "%d%s" % [total_val, suffix]
	val_lbl.add_theme_font_override("font", GothicStyle.get_header_font())
	val_lbl.add_theme_font_size_override("font_size", 16)
	val_lbl.add_theme_color_override("font_color", GothicStyle.IVORY)
	row.add_child(val_lbl)
	if hover_delta != 0:
		var d_lbl: Label = Label.new()
		d_lbl.text = "%s%d%s" % ["+" if hover_delta > 0 else "", hover_delta, suffix]
		d_lbl.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		d_lbl.add_theme_font_size_override("font_size", 11)
		d_lbl.add_theme_color_override("font_color", Color(0.32, 1.0, 0.56) if hover_delta > 0 else GothicStyle.CRIMSON.lightened(0.2))
		row.add_child(d_lbl)
	elif bonus_val > 0:
		var b_lbl: Label = Label.new()
		b_lbl.text = "(+%d%s)" % [bonus_val, suffix]
		b_lbl.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		b_lbl.add_theme_font_size_override("font_size", 10)
		b_lbl.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
		row.add_child(b_lbl)


func _refresh_relic_vault() -> void:
	for slot: String in SLOT_ORDER:
		if _tab_buttons.has(slot):
			GothicStyle.apply_chamfer_button_theme(_tab_buttons[slot] as Button, slot == _selected_slot, false, 10)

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

		var border_col: Color = GothicStyle.GOLD_BRIGHT if is_equipped_here else (GothicStyle.ICE_CYAN_BRIGHT if is_unlocked else Color(0.24, 0.44, 0.56))
		var card: PanelContainer = PanelContainer.new()
		card.add_theme_stylebox_override("panel", GothicStyle.make_chamfer_panel_style(Color(0.04, 0.085, 0.115), border_col, 0.92, 6, 2 if is_equipped_here else 1))
		var r_copy: Dictionary = relic
		card.mouse_entered.connect(func() -> void:
			_hovered_relic = r_copy
			_refresh_stat_grid_only()
		)
		card.mouse_exited.connect(func() -> void:
			_hovered_relic = {}
			_refresh_stat_grid_only()
		)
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
		r_name.add_theme_font_size_override("font_size", 12)
		r_name.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT if is_equipped_here else GothicStyle.IVORY)
		ch.add_child(r_name)

		if is_equipped_here:
			ch.add_child(GothicStyle.make_badge_label("EQUIPPED", GothicStyle.GOLD_BRIGHT, 9))
		elif is_unlocked:
			ch.add_child(GothicStyle.make_badge_label("OWNED", GothicStyle.ICE_CYAN_BRIGHT, 9))
		else:
			ch.add_child(GothicStyle.make_badge_label("%d RP" % cost, GothicStyle.AMBER if rp >= cost else GothicStyle.CRIMSON, 9))

		var desc: Label = Label.new()
		desc.text = str(relic.get("desc", ""))
		desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		desc.add_theme_font_size_override("font_size", 11)
		desc.add_theme_color_override("font_color", Color(0.46, 0.96, 0.64))
		cv.add_child(desc)

		if not holder_name.is_empty():
			var hl: Label = Label.new()
			hl.text = "Held by %s (equipping transfers)" % holder_name
			hl.add_theme_font_size_override("font_size", 10)
			hl.add_theme_color_override("font_color", GothicStyle.AMBER)
			cv.add_child(hl)

		var action_btn: Button = Button.new()
		action_btn.custom_minimum_size = Vector2(0, 30)
		if is_equipped_here:
			action_btn.text = "EQUIPPED"
			action_btn.disabled = true
			GothicStyle.apply_chamfer_button_theme(action_btn, true, false, 10)
		elif is_unlocked:
			action_btn.text = "EQUIP RELIC"
			GothicStyle.apply_chamfer_button_theme(action_btn, true, false, 10)
			action_btn.pressed.connect(_on_equip_relic.bind(rid, str(relic.get("name", ""))))
		else:
			action_btn.text = "UNLOCK & EQUIP (%d RP)" % cost
			action_btn.disabled = rp < cost
			GothicStyle.apply_chamfer_button_theme(action_btn, rp >= cost, false, 10)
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
