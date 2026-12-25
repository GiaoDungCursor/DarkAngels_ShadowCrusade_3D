class_name MeshSculptor
extends RefCounted

static var _cache: Dictionary = {}


static func _add_tri(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, uva: Vector2, uvb: Vector2, uvc: Vector2) -> void:
	st.set_uv(uva)
	st.add_vertex(a)
	st.set_uv(uvb)
	st.add_vertex(b)
	st.set_uv(uvc)
	st.add_vertex(c)


static func _add_quad(st: SurfaceTool, bl: Vector3, br: Vector3, tr: Vector3, tl: Vector3, u0: float = 0.0, v0: float = 0.0, u1: float = 1.0, v1: float = 1.0) -> void:
	# Clockwise front face winding for Godot (outward normal = cross(c - a, b - a))
	_add_tri(st, bl, tl, tr, Vector2(u0, v0), Vector2(u0, v1), Vector2(u1, v1))
	_add_tri(st, bl, tr, br, Vector2(u0, v0), Vector2(u1, v1), Vector2(u1, v0))


static func loft_profile(rings: Array, segments: int = 14, cap_bottom: bool = true, cap_top: bool = true, cache_key: String = "") -> ArrayMesh:
	if not cache_key.is_empty() and _cache.has(cache_key):
		return _cache[cache_key] as ArrayMesh
	if rings.size() < 2 or segments < 3:
		return ArrayMesh.new()

	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)

	var ring_pts: Array = []
	for r_idx: int in range(rings.size()):
		var rd: Dictionary = rings[r_idx] as Dictionary
		var y: float = float(rd.get("y", 0.0))
		var rx: float = maxf(0.004, float(rd.get("rx", 0.1)))
		var rz: float = maxf(0.004, float(rd.get("rz", rx)))
		var ox: float = float(rd.get("ox", 0.0))
		var oz: float = float(rd.get("oz", 0.0))
		var pts: Array[Vector3] = []
		for s: int in range(segments):
			var ang: float = (float(s) / float(segments)) * TAU
			pts.append(Vector3(ox + sin(ang) * rx, y, oz + cos(ang) * rz))
		ring_pts.append(pts)

	var denom_r: float = maxf(1.0, float(rings.size() - 1))
	for r_idx: int in range(rings.size() - 1):
		var cur: Array = ring_pts[r_idx] as Array
		var nxt: Array = ring_pts[r_idx + 1] as Array
		var v0: float = float(r_idx) / denom_r
		var v1: float = float(r_idx + 1) / denom_r
		for s: int in range(segments):
			var sn: int = (s + 1) % segments
			var u0: float = float(s) / float(segments)
			var u1: float = float(s + 1) / float(segments)
			var bl: Vector3 = cur[s] as Vector3
			var br: Vector3 = cur[sn] as Vector3
			var tr: Vector3 = nxt[sn] as Vector3
			var tl: Vector3 = nxt[s] as Vector3
			_add_quad(st, bl, br, tr, tl, u0, v0, u1, v1)

	if cap_bottom:
		var rd0: Dictionary = rings[0] as Dictionary
		var c0: Vector3 = Vector3(float(rd0.get("ox", 0.0)), float(rd0.get("y", 0.0)), float(rd0.get("oz", 0.0)))
		var pts0: Array = ring_pts[0] as Array
		for s: int in range(segments):
			var sn: int = (s + 1) % segments
			_add_tri(st, c0, pts0[s] as Vector3, pts0[sn] as Vector3, Vector2(0.5, 0.5), Vector2(0.0, 0.0), Vector2(1.0, 0.0))

	if cap_top:
		var last: int = rings.size() - 1
		var rdn: Dictionary = rings[last] as Dictionary
		var cn: Vector3 = Vector3(float(rdn.get("ox", 0.0)), float(rdn.get("y", 0.0)), float(rdn.get("oz", 0.0)))
		var ptsn: Array = ring_pts[last] as Array
		for s: int in range(segments):
			var sn: int = (s + 1) % segments
			_add_tri(st, cn, ptsn[sn] as Vector3, ptsn[s] as Vector3, Vector2(0.5, 0.5), Vector2(1.0, 1.0), Vector2(0.0, 1.0))

	st.generate_normals()
	var mesh: ArrayMesh = st.commit()
	if not cache_key.is_empty():
		_cache[cache_key] = mesh
	return mesh


static func make_pauldron(radius: float, arc_rad: float = 2.35, width: float = 0.30, segments: int = 12) -> ArrayMesh:
	var key: String = "pauldron_%.3f_%.2f_%.3f_%d" % [radius, arc_rad, width, segments]
	if _cache.has(key):
		return _cache[key] as ArrayMesh

	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)

	var thick: float = maxf(0.025, radius * 0.16)
	var rows: int = 4
	var half_w: float = width * 0.5
	var outer_grid: Array = []
	var inner_grid: Array = []

	for row: int in range(rows + 1):
		var v: float = float(row) / float(rows) # 0 = front (-Z) .. 1 = back (+Z) -> symmetric around Z=0
		var z: float = lerpf(-half_w, half_w, v)
		var dome: float = sin(v * PI)
		var r_out: float = radius * (0.86 + 0.22 * dome)
		var r_in: float = maxf(0.01, r_out - thick)
		var row_o: Array[Vector3] = []
		var row_i: Array[Vector3] = []
		for s: int in range(segments + 1):
			var u: float = float(s) / float(segments)
			var ang: float = lerpf(-arc_rad * 0.5, arc_rad * 0.5, u)
			var sx: float = sin(ang)
			var cy: float = cos(ang)
			# Slight flared bottom lip for iconic Warhammer pauldron silhouette
			var flare: float = 1.0 + 0.10 * pow(absf(u * 2.0 - 1.0), 3.0)
			row_o.append(Vector3(sx * r_out * flare, cy * r_out, z))
			row_i.append(Vector3(sx * r_in, cy * r_in, z))
		outer_grid.append(row_o)
		inner_grid.append(row_i)

	for r: int in range(rows):
		var ro0: Array = outer_grid[r] as Array
		var ro1: Array = outer_grid[r + 1] as Array
		var ri0: Array = inner_grid[r] as Array
		var ri1: Array = inner_grid[r + 1] as Array
		for s: int in range(segments):
			var u0: float = float(s) / float(segments)
			var u1: float = float(s + 1) / float(segments)
			var v0: float = float(r) / float(rows)
			var v1: float = float(r + 1) / float(rows)
			_add_quad(st, ro0[s] as Vector3, ro0[s + 1] as Vector3, ro1[s + 1] as Vector3, ro1[s] as Vector3, u0, v0, u1, v1)
			_add_quad(st, ri0[s + 1] as Vector3, ri0[s] as Vector3, ri1[s] as Vector3, ri1[s + 1] as Vector3, u0, v0, u1, v1)

	# Seal front & back rims
	for s: int in range(segments):
		var fo0: Vector3 = (outer_grid[0] as Array)[s] as Vector3
		var fo1: Vector3 = (outer_grid[0] as Array)[s + 1] as Vector3
		var fi0: Vector3 = (inner_grid[0] as Array)[s] as Vector3
		var fi1: Vector3 = (inner_grid[0] as Array)[s + 1] as Vector3
		_add_quad(st, fi0, fi1, fo1, fo0)
		var bo0: Vector3 = (outer_grid[rows] as Array)[s] as Vector3
		var bo1: Vector3 = (outer_grid[rows] as Array)[s + 1] as Vector3
		var bi0: Vector3 = (inner_grid[rows] as Array)[s] as Vector3
		var bi1: Vector3 = (inner_grid[rows] as Array)[s + 1] as Vector3
		_add_quad(st, bo0, bo1, bi1, bi0)

	# Seal left & right bottom lips
	for r: int in range(rows):
		var lo0: Vector3 = (outer_grid[r] as Array)[0] as Vector3
		var lo1: Vector3 = (outer_grid[r + 1] as Array)[0] as Vector3
		var li0: Vector3 = (inner_grid[r] as Array)[0] as Vector3
		var li1: Vector3 = (inner_grid[r + 1] as Array)[0] as Vector3
		_add_quad(st, lo0, lo1, li1, li0)
		var ro_0: Vector3 = (outer_grid[r] as Array)[segments] as Vector3
		var ro_1: Vector3 = (outer_grid[r + 1] as Array)[segments] as Vector3
		var ri_0: Vector3 = (inner_grid[r] as Array)[segments] as Vector3
		var ri_1: Vector3 = (inner_grid[r + 1] as Array)[segments] as Vector3
		_add_quad(st, ri_0, ri_1, ro_1, ro_0)

	st.generate_normals()
	var mesh: ArrayMesh = st.commit()
	_cache[key] = mesh
	return mesh


static func make_cape(width_top: float, width_bot: float, length: float, sweep_back: float, cols: int = 10, rows: int = 8) -> ArrayMesh:
	var key: String = "cape_%.3f_%.3f_%.3f_%.3f_%d_%d" % [width_top, width_bot, length, sweep_back, cols, rows]
	if _cache.has(key):
		return _cache[key] as ArrayMesh

	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)

	var grid: Array = []
	for r: int in range(rows + 1):
		var v: float = float(r) / float(rows)
		var w: float = lerpf(width_top, width_bot, pow(v, 0.85))
		var y: float = -v * length
		var z_base: float = -pow(v, 1.35) * sweep_back
		var row_pts: Array[Vector3] = []
		for c: int in range(cols + 1):
			var u: float = float(c) / float(cols)
			var x: float = (u - 0.5) * w
			var fold: float = sin(u * PI * 3.0) * 0.045 * v
			var curl: float = (1.0 - pow(absf(u * 2.0 - 1.0), 2.0)) * -0.05 * v
			row_pts.append(Vector3(x, y, z_base + fold + curl))
		grid.append(row_pts)

	for r: int in range(rows):
		var r0: Array = grid[r] as Array
		var r1: Array = grid[r + 1] as Array
		for c: int in range(cols):
			_add_quad(st, r1[c] as Vector3, r1[c + 1] as Vector3, r0[c + 1] as Vector3, r0[c] as Vector3, float(c) / float(cols), float(r + 1) / float(rows), float(c + 1) / float(cols), float(r) / float(rows))

	st.generate_normals()
	var mesh: ArrayMesh = st.commit()
	_cache[key] = mesh
	return mesh


static func make_blade(length: float, width: float, thickness: float, tip_frac: float = 0.24) -> ArrayMesh:
	var key: String = "blade_%.3f_%.3f_%.3f_%.2f" % [length, width, thickness, tip_frac]
	if _cache.has(key):
		return _cache[key] as ArrayMesh

	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)

	var shoulder_y: float = length * (1.0 - clampf(tip_frac, 0.08, 0.65))
	var hw: float = width * 0.5
	var ht: float = thickness * 0.5

	var b_l: Vector3 = Vector3(-hw, 0.0, 0.0)
	var b_r: Vector3 = Vector3(hw, 0.0, 0.0)
	var b_f: Vector3 = Vector3(0.0, 0.0, ht)
	var b_b: Vector3 = Vector3(0.0, 0.0, -ht)

	var m_l: Vector3 = Vector3(-hw * 0.88, shoulder_y, 0.0)
	var m_r: Vector3 = Vector3(hw * 0.88, shoulder_y, 0.0)
	var m_f: Vector3 = Vector3(0.0, shoulder_y, ht * 0.82)
	var m_b: Vector3 = Vector3(0.0, shoulder_y, -ht * 0.82)
	var tip: Vector3 = Vector3(0.0, length, 0.0)

	# 4 beveled body faces
	_add_quad(st, b_l, b_f, m_f, m_l)
	_add_quad(st, b_f, b_r, m_r, m_f)
	_add_quad(st, b_r, b_b, m_b, m_r)
	_add_quad(st, b_b, b_l, m_l, m_b)
	# 4 tip triangles
	_add_tri(st, m_l, tip, m_f, Vector2(0, 0), Vector2(0.5, 1), Vector2(1, 0))
	_add_tri(st, m_f, tip, m_r, Vector2(0, 0), Vector2(0.5, 1), Vector2(1, 0))
	_add_tri(st, m_r, tip, m_b, Vector2(0, 0), Vector2(0.5, 1), Vector2(1, 0))
	_add_tri(st, m_b, tip, m_l, Vector2(0, 0), Vector2(0.5, 1), Vector2(1, 0))
	# Bottom cap
	_add_tri(st, b_l, b_b, b_f, Vector2(0, 0), Vector2(1, 0), Vector2(0.5, 1))
	_add_tri(st, b_f, b_b, b_r, Vector2(0, 0), Vector2(1, 0), Vector2(0.5, 1))

	st.generate_normals()
	var mesh: ArrayMesh = st.commit()
	_cache[key] = mesh
	return mesh


static func make_wing_fin(span: float, height: float, thickness: float) -> ArrayMesh:
	var key: String = "wing_%.3f_%.3f_%.3f" % [span, height, thickness]
	if _cache.has(key):
		return _cache[key] as ArrayMesh

	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)

	var ht: float = thickness * 0.5
	var f0: Vector3 = Vector3(0.0, 0.0, ht)
	var f1: Vector3 = Vector3(span * 0.45, height * 0.16, ht * 0.85)
	var f2: Vector3 = Vector3(span, height, 0.0)
	var f3: Vector3 = Vector3(span * 0.62, height * 0.88, ht * 0.6)
	var f4: Vector3 = Vector3(span * 0.24, height * 0.56, ht)
	var b0: Vector3 = Vector3(0.0, 0.0, -ht)
	var b1: Vector3 = Vector3(span * 0.45, height * 0.16, -ht * 0.85)
	var b3: Vector3 = Vector3(span * 0.62, height * 0.88, -ht * 0.6)
	var b4: Vector3 = Vector3(span * 0.24, height * 0.56, -ht)

	# Front face
	_add_tri(st, f0, f4, f1, Vector2(0, 0), Vector2(0.3, 0.6), Vector2(0.5, 0.2))
	_add_tri(st, f4, f3, f1, Vector2(0.3, 0.6), Vector2(0.6, 0.9), Vector2(0.5, 0.2))
	_add_tri(st, f1, f3, f2, Vector2(0.5, 0.2), Vector2(0.6, 0.9), Vector2(1, 1))
	# Back face
	_add_tri(st, b0, b1, b4, Vector2(0, 0), Vector2(0.5, 0.2), Vector2(0.3, 0.6))
	_add_tri(st, b4, b1, b3, Vector2(0.3, 0.6), Vector2(0.5, 0.2), Vector2(0.6, 0.9))
	_add_tri(st, b1, f2, b3, Vector2(0.5, 0.2), Vector2(1, 1), Vector2(0.6, 0.9))
	# Edges
	_add_quad(st, b0, f0, f4, b4)
	_add_quad(st, b4, f4, f3, b3)
	_add_tri(st, b3, f3, f2, Vector2(0, 0), Vector2(1, 0), Vector2(0.5, 1))
	_add_quad(st, f0, b0, b1, f1)
	_add_tri(st, f1, b1, f2, Vector2(0, 0), Vector2(1, 0), Vector2(0.5, 1))

	st.generate_normals()
	var mesh: ArrayMesh = st.commit()
	_cache[key] = mesh
	return mesh


static func make_beveled_box(size: Vector3, bevel: float = 0.025) -> ArrayMesh:
	var key: String = "bbox_%.3f_%.3f_%.3f_%.3f" % [size.x, size.y, size.z, bevel]
	if _cache.has(key):
		return _cache[key] as ArrayMesh

	var b: float = minf(bevel, minf(size.x, minf(size.y, size.z)) * 0.28)
	var hx: float = maxf(0.005, size.x * 0.5)
	var hy: float = maxf(0.005, size.y * 0.5)
	var hz: float = maxf(0.005, size.z * 0.5)
	var ix: float = maxf(0.002, hx - b)
	var iz: float = maxf(0.002, hz - b)

	var rings: Array = [
		{"y": -hy, "rx": ix, "rz": iz},
		{"y": -hy + b, "rx": hx, "rz": hz},
		{"y": hy - b, "rx": hx, "rz": hz},
		{"y": hy, "rx": ix, "rz": iz}
	]
	var mesh: ArrayMesh = loft_profile(rings, 8, true, true, key)
	return mesh
