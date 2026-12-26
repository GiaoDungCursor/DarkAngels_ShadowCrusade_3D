extends Control

const QA_OUTPUT_PATH: String = "C:/Users/Admin/.gemini/antigravity/brain/f4f34b2f-8bc9-4728-a487-1e1dcefbf91f/qa_captures/qa_main_menu.png"
const BG_TEXTURE_PATH: String = "res://assets/images/backgrounds/bg_main_menu.png"

const KB_MIN_SCALE: float = 1.03
const KB_MAX_SCALE: float = 1.09
const KB_PERIOD_SEC: float = 18.0
const PARALLAX_MAX_PX: float = 18.0
const PARALLAX_LERP_SPEED: float = 4.2
const BG_BLEED_PX: float = 22.0

var _bg_holder: Control
var _bg_rect: TextureRect
var _vfx_overlay: MenuAtmosphericVFX
var _kb_time: float = 0.0
var _bg_pan: Vector2 = Vector2.ZERO
var _has_mouse_moved: bool = false
var _continue_btn: Button
var _armory: ArmoryPanel
var _codex: CodexPanel
var _settings: SettingsDialog


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	_build_living_backdrop()
	_build_scrim()
	_build_atmospheric_vfx()
	_build_campaign_pill()
	_build_title_column()
	_build_corner_footer()
	_build_modals()
	_play_menu_music()
	_publish_playtest_state()
	_check_qa_capture()


func _input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_has_mouse_moved = true


func _process(delta: float) -> void:
	_kb_time += delta
	if _bg_rect == null or _bg_holder == null:
		return

	var wave: float = 0.5 - 0.5 * cos(_kb_time * (TAU / KB_PERIOD_SEC))
	var kb_scale: float = lerpf(KB_MIN_SCALE, KB_MAX_SCALE, wave)

	var vp_size: Vector2 = _bg_holder.size
	if vp_size.x <= 1.0 or vp_size.y <= 1.0:
		vp_size = Vector2(1440.0, 900.0)

	var norm_x: float = 0.0
	var norm_y: float = 0.0
	if _has_mouse_moved:
		var mouse_pos: Vector2 = get_viewport().get_mouse_position()
		norm_x = clampf((mouse_pos.x / vp_size.x) * 2.0 - 1.0, -1.0, 1.0)
		norm_y = clampf((mouse_pos.y / vp_size.y) * 2.0 - 1.0, -1.0, 1.0)
	var target_pan: Vector2 = Vector2(-norm_x * PARALLAX_MAX_PX, -norm_y * PARALLAX_MAX_PX)
	_bg_pan = _bg_pan.lerp(target_pan, clampf(delta * PARALLAX_LERP_SPEED, 0.0, 1.0))

	_bg_rect.pivot_offset = _bg_rect.size * 0.5
	_bg_rect.scale = Vector2(kb_scale, kb_scale)
	_bg_rect.position = Vector2(-BG_BLEED_PX, -BG_BLEED_PX) + _bg_pan

	if _vfx_overlay != null:
		_vfx_overlay.set_parallax_norm(Vector2(norm_x, norm_y))


func _build_living_backdrop() -> void:
	_bg_holder = Control.new()
	_bg_holder.name = "LivingBackdropHolder"
	_bg_holder.set_anchors_preset(Control.PRESET_FULL_RECT)
	_bg_holder.clip_contents = true
	_bg_holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_bg_holder)

	_bg_rect = TextureRect.new()
	_bg_rect.name = "MainMenuIllustration"
	_bg_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_bg_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	_bg_rect.texture = GothicStyle.load_texture_safe(BG_TEXTURE_PATH)
	_bg_rect.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	_bg_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_bg_holder.add_child(_bg_rect)

	_bg_holder.resized.connect(_sync_bg_rect_size)
	_sync_bg_rect_size()


func _sync_bg_rect_size() -> void:
	if _bg_holder == null or _bg_rect == null:
		return
	var base_size: Vector2 = _bg_holder.size
	if base_size.x <= 1.0 or base_size.y <= 1.0:
		base_size = get_viewport_rect().size
	if base_size.x <= 1.0 or base_size.y <= 1.0:
		base_size = Vector2(1440.0, 900.0)
	_bg_rect.size = base_size + Vector2(BG_BLEED_PX * 2.0, BG_BLEED_PX * 2.0)
	_bg_rect.pivot_offset = _bg_rect.size * 0.5
	_bg_rect.position = Vector2(-BG_BLEED_PX, -BG_BLEED_PX) + _bg_pan
	_bg_rect.scale = Vector2(KB_MIN_SCALE, KB_MIN_SCALE)


func _build_scrim() -> void:
	# Left-to-right dark obsidian scrim so title & buttons pop crisply
	# while the hooded Dark Angels cathedral knights on the right shine unobstructed
	var grad: Gradient = Gradient.new()
	grad.offsets = PackedFloat32Array([0.0, 0.24, 0.44, 0.56, 1.0])
	grad.colors = PackedColorArray([
		Color(0.015, 0.02, 0.025, 0.90),
		Color(0.015, 0.02, 0.025, 0.72),
		Color(0.015, 0.02, 0.025, 0.22),
		Color(0.015, 0.02, 0.025, 0.02),
		Color(0.015, 0.02, 0.025, 0.0)
	])
	var gtex: GradientTexture2D = GradientTexture2D.new()
	gtex.gradient = grad
	gtex.width = 512
	gtex.height = 8
	gtex.fill = GradientTexture2D.FILL_LINEAR
	gtex.fill_from = Vector2(0.0, 0.5)
	gtex.fill_to = Vector2(1.0, 0.5)

	var scrim: TextureRect = TextureRect.new()
	scrim.name = "ObsidianSideScrim"
	scrim.set_anchors_preset(Control.PRESET_FULL_RECT)
	scrim.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	scrim.stretch_mode = TextureRect.STRETCH_SCALE
	scrim.texture = gtex
	scrim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(scrim)

	# Subtle dark radial vignette framing edges without dimming the cathedral knights
	var rgrad: Gradient = Gradient.new()
	rgrad.offsets = PackedFloat32Array([0.0, 0.56, 0.84, 1.0])
	rgrad.colors = PackedColorArray([
		Color(0.01, 0.01, 0.015, 0.0),
		Color(0.01, 0.01, 0.015, 0.03),
		Color(0.01, 0.01, 0.015, 0.28),
		Color(0.008, 0.01, 0.014, 0.62)
	])
	var rgtex: GradientTexture2D = GradientTexture2D.new()
	rgtex.gradient = rgrad
	rgtex.width = 512
	rgtex.height = 512
	rgtex.fill = GradientTexture2D.FILL_RADIAL
	rgtex.fill_from = Vector2(0.58, 0.44)
	rgtex.fill_to = Vector2(1.10, 0.44)

	var radial_vignette: TextureRect = TextureRect.new()
	radial_vignette.name = "RadialVignette"
	radial_vignette.set_anchors_preset(Control.PRESET_FULL_RECT)
	radial_vignette.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	radial_vignette.stretch_mode = TextureRect.STRETCH_SCALE
	radial_vignette.texture = rgtex
	radial_vignette.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(radial_vignette)

	# Subtle bottom grounding gradient for footer legibility
	var vgrad: Gradient = Gradient.new()
	vgrad.offsets = PackedFloat32Array([0.0, 0.80, 1.0])
	vgrad.colors = PackedColorArray([
		Color(0.01, 0.015, 0.02, 0.0),
		Color(0.01, 0.015, 0.02, 0.06),
		Color(0.01, 0.015, 0.02, 0.50)
	])
	var vgtex: GradientTexture2D = GradientTexture2D.new()
	vgtex.gradient = vgrad
	vgtex.width = 8
	vgtex.height = 256
	vgtex.fill = GradientTexture2D.FILL_LINEAR
	vgtex.fill_from = Vector2(0.5, 0.0)
	vgtex.fill_to = Vector2(0.5, 1.0)

	var vscrim: TextureRect = TextureRect.new()
	vscrim.name = "BottomVignette"
	vscrim.set_anchors_preset(Control.PRESET_FULL_RECT)
	vscrim.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	vscrim.stretch_mode = TextureRect.STRETCH_SCALE
	vscrim.texture = vgtex
	vscrim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(vscrim)


func _build_atmospheric_vfx() -> void:
	_vfx_overlay = MenuAtmosphericVFX.new()
	_vfx_overlay.name = "AtmosphericVFXOverlay"
	add_child(_vfx_overlay)


func _build_campaign_pill() -> void:
	var has_save: bool = false
	var rp: int = 120
	var stars: int = 0
	var op_idx: int = 0
	if has_node("/root/CampaignManager"):
		var cm: Node = get_node("/root/CampaignManager")
		has_save = bool(cm.get("has_save"))
		rp = int(cm.get("requisition_points"))
		stars = int(cm.call("get_total_stars"))
		op_idx = int(cm.get("pending_mission_index"))

	var pill: PanelContainer = PanelContainer.new()
	pill.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	pill.offset_left = -330
	pill.offset_right = -18
	pill.offset_top = 20
	pill.offset_bottom = 56
	var psb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(GothicStyle.SLATE_DARK, GothicStyle.ICE_CYAN, 0.78, 8, 1)
	psb.content_margin_left = 14
	psb.content_margin_right = 14
	psb.content_margin_top = 5
	psb.content_margin_bottom = 5
	pill.add_theme_stylebox_override("panel", psb)
	add_child(pill)

	var lbl: Label = Label.new()
	var romans: Array[String] = ["I", "II", "III", "IV"]
	var roman: String = romans[clampi(op_idx, 0, 3)]
	if has_save:
		lbl.text = "OP %s  •  STARS %d/12  •  %d RP" % [roman, stars, rp]
	else:
		lbl.text = "READY FOR DEPLOYMENT  •  CALIBAN ECHO"
	lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl.add_theme_font_override("font", GothicStyle.get_header_font())
	lbl.add_theme_font_size_override("font_size", 10)
	lbl.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT if not has_save else GothicStyle.GOLD_BRIGHT)
	pill.add_child(lbl)


func _build_title_column() -> void:
	var margin: MarginContainer = MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	margin.custom_minimum_size = Vector2(430, 0)
	margin.add_theme_constant_override("margin_left", 54)
	margin.add_theme_constant_override("margin_top", 60)
	margin.add_theme_constant_override("margin_bottom", 84)
	add_child(margin)

	var col: VBoxContainer = VBoxContainer.new()
	col.alignment = BoxContainer.ALIGNMENT_CENTER
	col.add_theme_constant_override("separation", 6)
	margin.add_child(col)

	var emblem: Label = Label.new()
	emblem.text = "I ST LEGION  •  INNER CIRCLE"
	emblem.add_theme_font_override("font", GothicStyle.get_header_font())
	emblem.add_theme_font_size_override("font_size", 11)
	emblem.add_theme_color_override("font_color", GothicStyle.ICE_CYAN_BRIGHT)
	col.add_child(emblem)

	var main_title: Label = Label.new()
	main_title.text = "DARK ANGELS"
	main_title.add_theme_font_override("font", GothicStyle.get_header_font())
	main_title.add_theme_font_size_override("font_size", 52)
	main_title.add_theme_color_override("font_color", GothicStyle.IVORY)
	main_title.add_theme_color_override("font_shadow_color", Color(0.0, 0.0, 0.0, 0.96))
	main_title.add_theme_constant_override("shadow_offset_y", 4)
	main_title.add_theme_constant_override("shadow_offset_x", 2)
	col.add_child(main_title)

	var sub_title: Label = Label.new()
	sub_title.text = "SHADOW CRUSADE"
	sub_title.add_theme_font_override("font", GothicStyle.get_header_font())
	sub_title.add_theme_font_size_override("font_size", 24)
	sub_title.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	sub_title.add_theme_color_override("font_shadow_color", Color(0.0, 0.0, 0.0, 0.94))
	sub_title.add_theme_constant_override("shadow_offset_y", 2)
	col.add_child(sub_title)

	var tagline: Label = Label.new()
	tagline.text = "CALIBAN ECHO SECTOR  •  3D TACTICAL COMMAND"
	tagline.add_theme_font_size_override("font_size", 10)
	tagline.add_theme_color_override("font_color", Color(0.70, 0.86, 0.90, 0.88))
	col.add_child(tagline)

	var sp1: Control = Control.new()
	sp1.custom_minimum_size = Vector2(0, 8)
	col.add_child(sp1)

	# Sleek gothic diamond hairline divider
	var div_row: HBoxContainer = HBoxContainer.new()
	div_row.custom_minimum_size = Vector2(310, 8)
	div_row.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	div_row.add_theme_constant_override("separation", 6)
	div_row.alignment = BoxContainer.ALIGNMENT_CENTER
	var d_l: ColorRect = ColorRect.new()
	d_l.custom_minimum_size = Vector2(130, 1)
	d_l.color = Color(GothicStyle.ICE_CYAN.r, GothicStyle.ICE_CYAN.g, GothicStyle.ICE_CYAN.b, 0.72)
	d_l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var d_mid: ColorRect = ColorRect.new()
	d_mid.custom_minimum_size = Vector2(7, 7)
	d_mid.color = GothicStyle.GOLD_BRIGHT
	d_mid.rotation = deg_to_rad(45.0)
	d_mid.pivot_offset = Vector2(3.5, 3.5)
	d_mid.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var d_r: ColorRect = ColorRect.new()
	d_r.custom_minimum_size = Vector2(150, 1)
	d_r.color = Color(GothicStyle.GOLD.r, GothicStyle.GOLD.g, GothicStyle.GOLD.b, 0.65)
	d_r.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	div_row.add_child(d_l)
	div_row.add_child(d_mid)
	div_row.add_child(d_r)
	col.add_child(div_row)

	var sp2: Control = Control.new()
	sp2.custom_minimum_size = Vector2(0, 16)
	col.add_child(sp2)

	var btn_box: VBoxContainer = VBoxContainer.new()
	btn_box.custom_minimum_size = Vector2(300, 0)
	btn_box.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	btn_box.add_theme_constant_override("separation", 8)
	col.add_child(btn_box)

	var has_save: bool = false
	if has_node("/root/CampaignManager"):
		has_save = bool(get_node("/root/CampaignManager").get("has_save"))

	_continue_btn = Button.new()
	_continue_btn.text = "CONTINUE CRUSADE"
	_continue_btn.custom_minimum_size = Vector2(300, 48)
	_continue_btn.visible = has_save
	GothicStyle.apply_chamfer_button_theme(_continue_btn, true, false, 15)
	_continue_btn.pressed.connect(_on_continue_pressed)
	btn_box.add_child(_continue_btn)

	var new_btn: Button = Button.new()
	new_btn.text = "NEW CRUSADE"
	if not has_save:
		new_btn.custom_minimum_size = Vector2(300, 48)
		GothicStyle.apply_chamfer_button_theme(new_btn, true, false, 15)
	else:
		new_btn.custom_minimum_size = Vector2(280, 38)
		GothicStyle.apply_sleek_rail_button(new_btn, 14, GothicStyle.GOLD_BRIGHT)
	new_btn.pressed.connect(_on_new_crusade_pressed)
	btn_box.add_child(new_btn)

	var gap_after_cta: Control = Control.new()
	gap_after_cta.custom_minimum_size = Vector2(0, 4)
	btn_box.add_child(gap_after_cta)

	var skirmish_btn: Button = Button.new()
	skirmish_btn.text = "SKIRMISH BATTLE"
	skirmish_btn.custom_minimum_size = Vector2(280, 38)
	GothicStyle.apply_sleek_rail_button(skirmish_btn, 14, GothicStyle.ICE_CYAN_BRIGHT)
	skirmish_btn.pressed.connect(_on_skirmish_pressed)
	btn_box.add_child(skirmish_btn)

	var armory_btn: Button = Button.new()
	armory_btn.text = "RELIC ARMORY"
	armory_btn.custom_minimum_size = Vector2(280, 38)
	GothicStyle.apply_sleek_rail_button(armory_btn, 14, GothicStyle.ICE_CYAN_BRIGHT)
	armory_btn.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		_armory.open()
	)
	btn_box.add_child(armory_btn)

	var codex_btn: Button = Button.new()
	codex_btn.text = "LIBRARIUM CODEX"
	codex_btn.custom_minimum_size = Vector2(280, 38)
	GothicStyle.apply_sleek_rail_button(codex_btn, 14, GothicStyle.ICE_CYAN_BRIGHT)
	codex_btn.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		_codex.open("lore")
	)
	btn_box.add_child(codex_btn)

	var settings_btn: Button = Button.new()
	settings_btn.text = "COMMAND SETTINGS"
	settings_btn.custom_minimum_size = Vector2(280, 38)
	GothicStyle.apply_sleek_rail_button(settings_btn, 14, GothicStyle.ICE_CYAN_BRIGHT)
	settings_btn.pressed.connect(func() -> void:
		GothicStyle.play_click_safe(self)
		_settings.open()
	)
	btn_box.add_child(settings_btn)

	# Tucked standalone EXIT button in bottom-left corner
	if not OS.has_feature("web"):
		var exit_btn: Button = Button.new()
		exit_btn.text = "EXIT GAME"
		exit_btn.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
		exit_btn.offset_left = 72
		exit_btn.offset_right = 186
		exit_btn.offset_top = -54
		exit_btn.offset_bottom = -20
		GothicStyle.apply_chamfer_button_theme(exit_btn, false, true, 10)
		exit_btn.pressed.connect(func() -> void:
			GothicStyle.play_click_safe(self)
			get_tree().quit()
		)
		add_child(exit_btn)


func _publish_playtest_state() -> void:
	if not OS.has_feature("web"):
		return
	var has_save: bool = false
	if has_node("/root/CampaignManager"):
		has_save = bool(get_node("/root/CampaignManager").get("has_save"))
	var payload: String = JSON.stringify({
		"scene": "main_menu",
		"has_save": has_save
	})
	JavaScriptBridge.eval("window.__OHMYGAME_PLAYTEST__ = () => (%s);" % payload)


func _make_menu_button(label_text: String, primary: bool, danger: bool) -> Button:
	var btn: Button = Button.new()
	btn.text = label_text
	btn.custom_minimum_size = Vector2(290, 42)
	btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
	GothicStyle.apply_button_theme(btn, primary, danger, 14)
	var ns: StyleBoxFlat = btn.get_theme_stylebox("normal").duplicate() as StyleBoxFlat
	ns.content_margin_left = 18
	var hs: StyleBoxFlat = btn.get_theme_stylebox("hover").duplicate() as StyleBoxFlat
	hs.content_margin_left = 22
	var ps: StyleBoxFlat = btn.get_theme_stylebox("pressed").duplicate() as StyleBoxFlat
	ps.content_margin_left = 22
	btn.add_theme_stylebox_override("normal", ns)
	btn.add_theme_stylebox_override("hover", hs)
	btn.add_theme_stylebox_override("pressed", ps)
	return btn


func _build_corner_footer() -> void:
	var lbl: Label = Label.new()
	lbl.text = ("WEBGL2 PBR 3D  •  GODOT 4.4  •  FOR THE LION") if OS.has_feature("web") else ("FORWARD+ PBR 3D  •  GODOT 4.4  •  FOR THE LION")
	lbl.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	lbl.offset_left = -360
	lbl.offset_top = -34
	lbl.offset_right = -24
	lbl.offset_bottom = -12
	lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	lbl.add_theme_font_size_override("font_size", 10)
	lbl.add_theme_color_override("font_color", Color(0.76, 0.72, 0.58, 0.65))
	add_child(lbl)


func _build_modals() -> void:
	_armory = ArmoryPanel.new()
	add_child(_armory)
	_codex = CodexPanel.new()
	add_child(_codex)
	_settings = SettingsDialog.new()
	add_child(_settings)


func _play_menu_music() -> void:
	if has_node("/root/AudioManager"):
		get_node("/root/AudioManager").call("play_menu_music")


func _go_scene(path: String, title: String, hold: bool = false) -> void:
	if has_node("/root/SceneTransition"):
		get_node("/root/SceneTransition").call("transition_to_scene", path, title, hold)
	else:
		get_tree().change_scene_to_file(path)


func _on_continue_pressed() -> void:
	GothicStyle.play_click_safe(self)
	_go_scene("res://scenes/war_room.tscn", "ENTERING WAR ROOM...")


func _on_new_crusade_pressed() -> void:
	GothicStyle.play_click_safe(self)
	if has_node("/root/CampaignManager"):
		get_node("/root/CampaignManager").call("new_crusade")
	_go_scene("res://scenes/war_room.tscn", "INITIALIZING CRUSADE...")


func _on_skirmish_pressed() -> void:
	GothicStyle.play_click_safe(self)
	if has_node("/root/CampaignManager"):
		var cm: Node = get_node("/root/CampaignManager")
		cm.set("pending_mission_index", 0)
		cm.set("pending_drop_zone", Vector2i(2, 6))
	_go_scene("res://scenes/battlefield.tscn", "ORBITAL INSERTION...", true)


func _check_qa_capture() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var out_dir: String = "C:/Users/Admin/.gemini/antigravity/brain/f4f34b2f-8bc9-4728-a487-1e1dcefbf91f/qa_captures"
	if args.has("--qa-capture-armory"):
		DirAccess.make_dir_recursive_absolute(out_dir)
		_armory.open("azrael_varro")
		await get_tree().create_timer(1.1).timeout
		await RenderingServer.frame_post_draw
		var img_a: Image = get_viewport().get_texture().get_image()
		if img_a != null:
			var p_a: String = out_dir + "/qa_armory_3d.png"
			img_a.save_png(p_a)
			print("QA_SAVED: ", p_a)
		get_tree().quit(0)
		return
	if not args.has("--qa-capture-menu") and not args.has("--qa-capture-menu-v2"):
		return
	DirAccess.make_dir_recursive_absolute(out_dir)
	await get_tree().create_timer(0.85).timeout
	await RenderingServer.frame_post_draw
	var img: Image = get_viewport().get_texture().get_image()
	if img != null:
		var out_p: String = (out_dir + "/qa_main_menu_v2.png") if args.has("--qa-capture-menu-v2") else QA_OUTPUT_PATH
		var err: Error = img.save_png(out_p)
		print("QA Menu Capture saved (%s): err=%d" % [out_p, err])
	get_tree().quit(0)


class GodRay:
	var top_left: Vector2
	var top_right: Vector2
	var bot_left: Vector2
	var bot_right: Vector2
	var base_alpha: float
	var amp_alpha: float
	var speed: float
	var phase: float
	var sway_px: float
	var color: Color


class EmberSpark:
	var pos: Vector2
	var vel: Vector2
	var size: float
	var phase: float
	var flicker_speed: float
	var sway_amp: float
	var sway_freq: float
	var base_alpha: float
	var depth: float
	var core_color: Color
	var halo_color: Color


class MenuAtmosphericVFX extends Control:
	const EMBER_COUNT: int = 65

	var _time: float = 0.0
	var _parallax_norm: Vector2 = Vector2.ZERO
	var _parallax_smooth: Vector2 = Vector2.ZERO
	var _rays: Array[GodRay] = []
	var _embers: Array[EmberSpark] = []

	func _ready() -> void:
		set_anchors_preset(Control.PRESET_FULL_RECT)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		var mat: CanvasItemMaterial = CanvasItemMaterial.new()
		mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
		material = mat
		_init_god_rays()
		_init_embers()

	func set_parallax_norm(norm: Vector2) -> void:
		_parallax_norm = norm

	func _init_god_rays() -> void:
		var r0: GodRay = GodRay.new()
		r0.top_left = Vector2(0.84, -0.04)
		r0.top_right = Vector2(0.95, 0.08)
		r0.bot_left = Vector2(0.42, 0.62)
		r0.bot_right = Vector2(0.60, 0.78)
		r0.base_alpha = 0.070
		r0.amp_alpha = 0.030
		r0.speed = 0.42
		r0.phase = 0.2
		r0.sway_px = 18.0
		r0.color = Color(1.0, 0.86, 0.54, 1.0)
		_rays.append(r0)

		var r1: GodRay = GodRay.new()
		r1.top_left = Vector2(0.92, 0.04)
		r1.top_right = Vector2(1.05, 0.22)
		r1.bot_left = Vector2(0.50, 0.84)
		r1.bot_right = Vector2(0.76, 1.02)
		r1.base_alpha = 0.078
		r1.amp_alpha = 0.032
		r1.speed = 0.34
		r1.phase = 2.1
		r1.sway_px = 22.0
		r1.color = Color(1.0, 0.82, 0.46, 1.0)
		_rays.append(r1)

		var r2: GodRay = GodRay.new()
		r2.top_left = Vector2(0.97, 0.19)
		r2.top_right = Vector2(1.08, 0.34)
		r2.bot_left = Vector2(0.62, 0.94)
		r2.bot_right = Vector2(0.86, 1.08)
		r2.base_alpha = 0.068
		r2.amp_alpha = 0.028
		r2.speed = 0.49
		r2.phase = 4.3
		r2.sway_px = 16.0
		r2.color = Color(0.98, 0.80, 0.42, 1.0)
		_rays.append(r2)

	func _init_embers() -> void:
		var rng: RandomNumberGenerator = RandomNumberGenerator.new()
		rng.seed = 40001
		_embers.clear()

		var palette_halo: Array[Color] = [
			Color(1.0, 0.64, 0.18, 1.0),
			Color(1.0, 0.50, 0.14, 1.0),
			Color(1.0, 0.78, 0.34, 1.0),
			Color(0.98, 0.42, 0.10, 1.0),
		]
		var palette_core: Array[Color] = [
			Color(1.0, 0.94, 0.72, 1.0),
			Color(1.0, 0.86, 0.52, 1.0),
			Color(1.0, 0.96, 0.82, 1.0),
			Color(1.0, 0.76, 0.38, 1.0),
		]

		for i: int in range(EMBER_COUNT):
			var e: EmberSpark = EmberSpark.new()
			e.pos = Vector2(rng.randf_range(0.0, 1.0), rng.randf_range(0.0, 1.0))
			var is_hero: bool = i < 14
			e.depth = rng.randf_range(0.65, 1.15) if is_hero else rng.randf_range(0.25, 0.72)
			e.size = rng.randf_range(2.3, 3.8) if is_hero else rng.randf_range(1.0, 2.2)
			e.vel = Vector2(
				rng.randf_range(0.010, 0.032) * (0.7 + e.depth * 0.45),
				-rng.randf_range(0.024, 0.072) * (0.7 + e.depth * 0.45)
			)
			e.phase = rng.randf_range(0.0, TAU)
			e.flicker_speed = rng.randf_range(1.8, 5.2)
			e.sway_amp = rng.randf_range(0.004, 0.016)
			e.sway_freq = rng.randf_range(0.6, 1.7)
			e.base_alpha = rng.randf_range(0.55, 0.92) if is_hero else rng.randf_range(0.32, 0.76)
			var cidx: int = rng.randi_range(0, palette_halo.size() - 1)
			e.halo_color = palette_halo[cidx]
			e.core_color = palette_core[cidx]
			_embers.append(e)

	func _process(delta: float) -> void:
		_time += delta
		_parallax_smooth = _parallax_smooth.lerp(_parallax_norm, clampf(delta * 4.5, 0.0, 1.0))

		for e: EmberSpark in _embers:
			e.pos += e.vel * delta
			if e.pos.y < -0.05:
				e.pos.y = 1.05
				e.pos.x = fmod(e.pos.x + 0.618, 1.0)
			if e.pos.x > 1.05:
				e.pos.x = -0.04
			elif e.pos.x < -0.05:
				e.pos.x = 1.04

		queue_redraw()

	func _draw() -> void:
		var w: float = size.x
		var h: float = size.y
		if w <= 1.0 or h <= 1.0:
			return

		_draw_god_rays(w, h)
		_draw_embers(w, h)

	func _draw_god_rays(w: float, h: float) -> void:
		var ray_shift: Vector2 = -_parallax_smooth * 10.0
		for r: GodRay in _rays:
			var a: float = clampf(r.base_alpha + sin(_time * r.speed + r.phase) * r.amp_alpha, 0.04, 0.11)
			var sway: float = sin(_time * (r.speed * 0.65) + r.phase) * r.sway_px

			var tl: Vector2 = Vector2(r.top_left.x * w, r.top_left.y * h) + ray_shift * 0.4
			var tr: Vector2 = Vector2(r.top_right.x * w, r.top_right.y * h) + ray_shift * 0.4
			var bl: Vector2 = Vector2(r.bot_left.x * w + sway, r.bot_left.y * h) + ray_shift
			var br: Vector2 = Vector2(r.bot_right.x * w + sway, r.bot_right.y * h) + ray_shift

			var tm: Vector2 = tl.lerp(tr, 0.5)
			var bm: Vector2 = bl.lerp(br, 0.5)

			var ml: Vector2 = tl.lerp(bl, 0.44)
			var mm: Vector2 = tm.lerp(bm, 0.44)
			var mr: Vector2 = tr.lerp(br, 0.44)

			var c0: Color = Color(r.color.r, r.color.g, r.color.b, 0.0)
			var c_top_mid: Color = Color(r.color.r, r.color.g, r.color.b, a)
			var c_mid_mid: Color = Color(r.color.r, r.color.g, r.color.b, a * 0.58)

			# Upper soft feather pair
			draw_polygon(
				PackedVector2Array([tl, tm, mm, ml]),
				PackedColorArray([c0, c_top_mid, c_mid_mid, c0])
			)
			draw_polygon(
				PackedVector2Array([tm, tr, mr, mm]),
				PackedColorArray([c_top_mid, c0, c0, c_mid_mid])
			)
			# Lower fading feather pair
			draw_polygon(
				PackedVector2Array([ml, mm, bm, bl]),
				PackedColorArray([c0, c_mid_mid, c0, c0])
			)
			draw_polygon(
				PackedVector2Array([mm, mr, br, bm]),
				PackedColorArray([c_mid_mid, c0, c0, c0])
			)

	func _draw_embers(w: float, h: float) -> void:
		for e: EmberSpark in _embers:
			var sway_x: float = sin(_time * e.sway_freq + e.phase) * e.sway_amp
			var flicker: float = 0.58 + 0.42 * sin(_time * e.flicker_speed + e.phase * 1.7)
			var alpha: float = clampf(e.base_alpha * flicker, 0.05, 1.0)
			var p: Vector2 = Vector2((e.pos.x + sway_x) * w, e.pos.y * h) - _parallax_smooth * (e.depth * 24.0)

			var outer_c: Color = Color(e.halo_color.r, e.halo_color.g, e.halo_color.b, alpha * 0.16)
			var mid_c: Color = Color(e.halo_color.r, e.halo_color.g, e.halo_color.b, alpha * 0.36)
			var core_c: Color = Color(e.core_color.r, e.core_color.g, e.core_color.b, alpha * 0.92)

			draw_circle(p, e.size * 3.8, outer_c)
			draw_circle(p, e.size * 2.0, mid_c)
			draw_circle(p, maxf(0.9, e.size * 0.85), core_c)
