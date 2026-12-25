shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_disabled, diffuse_burley, specular_schlick_ggx;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 modulate_col : source_color = vec4(1.0);
uniform float flip_h = 0.0;
uniform float hit_flash = 0.0;
uniform float select_rim = 0.0;
uniform vec4 rim_color : source_color = vec4(1.0, 0.84, 0.32, 1.0);
uniform float tilt_back_rad = 0.22;

void vertex() {
	vec3 cam_pos = INV_VIEW_MATRIX[3].xyz;
	vec3 obj_pos = MODEL_MATRIX[3].xyz;
	vec3 to_cam = cam_pos - obj_pos;
	to_cam.y = 0.0;
	vec3 fwd = length(to_cam) > 0.0001 ? normalize(to_cam) : vec3(0.0, 0.0, 1.0);
	vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0), fwd));
	vec3 up = vec3(0.0, 1.0, 0.0);
	float c = cos(tilt_back_rad);
	float s = sin(tilt_back_rad);
	vec3 tilted_up = normalize(up * c - fwd * s);
	vec3 tilted_fwd = normalize(fwd * c + up * s);
	vec3 scale_v = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
	mat4 bb_model = mat4(
		vec4(right * scale_v.x, 0.0),
		vec4(tilted_up * scale_v.y, 0.0),
		vec4(tilted_fwd * scale_v.z, 0.0),
		vec4(obj_pos, 1.0)
	);
	MODELVIEW_MATRIX = VIEW_MATRIX * bb_model;
	NORMAL = normalize(vec3(0.0, 0.42, 0.90));
}

void fragment() {
	vec2 uv = vec2(mix(UV.x, 1.0 - UV.x, step(0.5, flip_h)), UV.y);
	vec4 tex = texture(albedo_tex, uv);
	if (tex.a < 0.38) {
		discard;
	}

	vec2 texel = 2.0 / vec2(textureSize(albedo_tex, 0));
	float a_l = texture(albedo_tex, uv + vec2(-texel.x, 0.0)).a;
	float a_r = texture(albedo_tex, uv + vec2(texel.x, 0.0)).a;
	float a_u = texture(albedo_tex, uv + vec2(0.0, -texel.y)).a;
	float a_d = texture(albedo_tex, uv + vec2(0.0, texel.y)).a;
	float min_nb = min(min(a_l, a_r), min(a_u, a_d));
	float edge_mask = clamp((1.0 - min_nb) * 1.45, 0.0, 1.0);

	// Subtle ink edge separation so miniatures stand out from busy stone backgrounds
	float dark_sep = mix(1.0, 0.86, edge_mask * (1.0 - select_rim * 0.85));
	float foot_ao = mix(0.74, 1.0, smoothstep(0.0, 0.16, 1.0 - uv.y));
	vec3 base_rgb = tex.rgb * modulate_col.rgb * foot_ao * dark_sep;

	ALBEDO = mix(base_rgb, vec3(1.0, 0.96, 0.88), hit_flash);
	EMISSION = rim_color.rgb * edge_mask * select_rim * 1.85 + tex.rgb * modulate_col.rgb * 0.14 + vec3(1.0, 0.92, 0.78) * hit_flash * 1.4;
	ROUGHNESS = 0.72;
	METALLIC = 0.08;
	SPECULAR = 0.25;
}
