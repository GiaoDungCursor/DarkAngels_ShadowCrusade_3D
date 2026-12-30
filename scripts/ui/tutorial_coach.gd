class_name TutorialCoach
extends Control

signal dismissed

const STEPS: Array[Dictionary] = [
	{
		"title": "1/5 • MOVE & CAMERA",
		"body": "Click inside the cyan border to move Azrael Varro (1 AP — 3 AP each turn). Pan with WASD, orbit with Z/X or Right-Drag, zoom with Scroll.",
		"accent": Color(0.32, 0.92, 1.0)
	},
	{
		"title": "2/5 • 100% HIT ATTACK",
		"body": "Press [F] FIRE or click any red-framed enemy or Ork Base directly. Player shots hit 100% — hover a target to preview exact damage & Stun.",
		"accent": Color(1.0, 0.68, 0.24)
	},
	{
		"title": "3/5 • ORBITAL CANNON [R]",
		"body": "Click the gold-bordered [R] CANNON button (3 CP) below! It calls a Strike Cruiser beam ANYWHERE on the map to obliterate Ork Bases & cover.",
		"accent": Color(1.0, 0.84, 0.26)
	},
	{
		"title": "4/5 • STUN & EXECUTE",
		"body": "Break an enemy's amber Stun bar (use [K] FORCE for +2 Stun), then click them to EXECUTE: instant kill + +1 AP to every living Marine!",
		"accent": Color(1.0, 0.44, 0.28)
	},
	{
		"title": "5/5 • DROP PODS & END TURN",
		"body": "Spend 2 CP on PODS: 2 (top-right) to drop Reserve Marines, plant [B] MELTA bombs near Bases, and press END TURN [SPACE] when done.",
		"accent": Color(0.38, 0.96, 0.66)
	}
]

var _step_idx: int = 0
var _card: PanelContainer = null
var _title_lbl: Label = null
var _body_lbl: Label = null
var _next_btn: Button = null
var _skip_btn: Button = null
var _progress_bar: ColorRect = null


func _init() -> void:
	visible = false
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	_build_ui()


func _build_ui() -> void:
	set_anchors_preset(Control.PRESET_TOP_LEFT)
	offset_left = 12
	offset_right = 374
	offset_top = 56
	offset_bottom = 200

	_card = PanelContainer.new()
	_card.custom_minimum_size = Vector2(360, 0)
	_card.mouse_filter = Control.MOUSE_FILTER_STOP
	var sb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(Color(0.025, 0.068, 0.095), GothicStyle.GOLD_BRIGHT, 0.94, 9, 2)
	sb.content_margin_left = 14
	sb.content_margin_right = 12
	sb.content_margin_top = 10
	sb.content_margin_bottom = 10
	_card.add_theme_stylebox_override("panel", sb)
	add_child(_card)

	var v: VBoxContainer = VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	v.mouse_filter = Control.MOUSE_FILTER_PASS
	_card.add_child(v)

	var hdr: HBoxContainer = HBoxContainer.new()
	hdr.add_theme_constant_override("separation", 8)
	v.add_child(hdr)

	_title_lbl = Label.new()
	_title_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_title_lbl.add_theme_font_override("font", GothicStyle.get_header_font())
	_title_lbl.add_theme_font_size_override("font_size", 11)
	_title_lbl.add_theme_color_override("font_color", GothicStyle.GOLD_BRIGHT)
	hdr.add_child(_title_lbl)

	_skip_btn = Button.new()
	_skip_btn.text = "SKIP"
	_skip_btn.custom_minimum_size = Vector2(48, 22)
	GothicStyle.apply_chamfer_button_theme(_skip_btn, false, true, 9)
	_skip_btn.pressed.connect(dismiss_permanently)
	hdr.add_child(_skip_btn)

	var pbg: ColorRect = ColorRect.new()
	pbg.custom_minimum_size = Vector2(0, 3)
	pbg.color = Color(0.08, 0.16, 0.22, 0.90)
	v.add_child(pbg)

	_progress_bar = ColorRect.new()
	_progress_bar.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	_progress_bar.anchor_right = 0.2
	_progress_bar.color = GothicStyle.GOLD_BRIGHT
	pbg.add_child(_progress_bar)

	_body_lbl = Label.new()
	_body_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_body_lbl.add_theme_font_size_override("font_size", 11)
	_body_lbl.add_theme_color_override("font_color", Color(0.90, 0.97, 1.0))
	v.add_child(_body_lbl)

	var bot: HBoxContainer = HBoxContainer.new()
	bot.alignment = BoxContainer.ALIGNMENT_END
	bot.add_theme_constant_override("separation", 6)
	v.add_child(bot)

	var hint_lbl: Label = Label.new()
	hint_lbl.text = "FIELD GUIDE • [H] FOR ALL CONTROLS"
	hint_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hint_lbl.add_theme_font_size_override("font_size", 8)
	hint_lbl.add_theme_color_override("font_color", Color(0.56, 0.78, 0.86))
	bot.add_child(hint_lbl)

	_next_btn = Button.new()
	_next_btn.text = "NEXT ->"
	_next_btn.custom_minimum_size = Vector2(78, 24)
	GothicStyle.apply_chamfer_button_theme(_next_btn, true, false, 9)
	_next_btn.pressed.connect(advance_step)
	bot.add_child(_next_btn)


func start_tutorial() -> void:
	_step_idx = 0
	visible = true
	_render_step()


func advance_step() -> void:
	GothicStyle.play_click_safe(self)
	if _step_idx + 1 >= STEPS.size():
		dismiss_permanently()
		return
	_step_idx += 1
	_render_step()


func notify_event(ev_kind: String) -> void:
	if not visible:
		return
	if _step_idx == 0 and ev_kind == "moved":
		_step_idx = 1
		_render_step()
	elif _step_idx == 1 and (ev_kind == "attacked" or ev_kind == "skill"):
		_step_idx = 2
		_render_step()
	elif _step_idx == 2 and ev_kind == "skill":
		_step_idx = 3
		_render_step()
	elif _step_idx == 4 and ev_kind == "end_turn":
		dismiss_permanently()


func dismiss_permanently() -> void:
	GothicStyle.play_click_safe(self)
	visible = false
	if is_inside_tree() and has_node("/root/CampaignManager"):
		get_node("/root/CampaignManager").call("update_setting", "show_tutorial", false)
	dismissed.emit()


func _render_step() -> void:
	if _card == null or _step_idx < 0 or _step_idx >= STEPS.size():
		return
	var s: Dictionary = STEPS[_step_idx]
	var acc: Color = s["accent"] as Color
	var sb: StyleBoxTexture = GothicStyle.make_chamfer_panel_style(Color(0.025, 0.068, 0.095), acc, 0.94, 9, 2)
	sb.content_margin_left = 14
	sb.content_margin_right = 12
	sb.content_margin_top = 10
	sb.content_margin_bottom = 10
	_card.add_theme_stylebox_override("panel", sb)
	_title_lbl.text = str(s["title"])
	_title_lbl.add_theme_color_override("font_color", acc.lightened(0.2))
	_body_lbl.text = str(s["body"])
	_progress_bar.anchor_right = float(_step_idx + 1) / float(STEPS.size())
	_progress_bar.color = acc
	_next_btn.text = "GOT IT" if _step_idx + 1 >= STEPS.size() else "NEXT ->"
