shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;

uniform vec4 color_deep : source_color = vec4(0.16, 0.025, 0.015, 1.0);
uniform vec4 color_hot : source_color = vec4(1.0, 0.42, 0.06, 1.0);
uniform float flow_speed = 0.25;
uniform float emission_strength = 2.4;
uniform float scale = 3.5;

// Tileable integer-period 2D hash for seamless procedural noise
vec2 hash22(vec2 p, float period) {
	p = mod(p, period);
	p = vec2(
		dot(p, vec2(127.1, 311.7)),
		dot(p, vec2(269.5, 183.3))
	);
	return fract(sin(p) * 43758.5453123);
}

float noise_tile(vec2 p, float period) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);

	float a = hash22(i + vec2(0.0, 0.0), period).x;
	float b = hash22(i + vec2(1.0, 0.0), period).x;
	float c = hash22(i + vec2(0.0, 1.0), period).x;
	float d = hash22(i + vec2(1.0, 1.0), period).x;

	return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}

float fbm_tile(vec2 p, float base_period) {
	float value = 0.0;
	float amp = 0.5;
	float period = max(1.0, round(base_period));
	for (int i = 0; i < 4; i++) {
		value += amp * noise_tile(p, period);
		p *= 2.0;
		period *= 2.0;
		amp *= 0.5;
	}
	return value;
}

void vertex() {
	float t = TIME * flow_speed * 2.4;
	float wave_a = sin(VERTEX.x * 1.45 + t * 1.25) * cos(VERTEX.z * 1.15 - t * 0.85);
	float wave_b = sin((VERTEX.x - VERTEX.z) * 2.1 + t * 1.6) * 0.45;
	float disp = (wave_a + wave_b) * 0.045;
	VERTEX += NORMAL * disp;
}

void fragment() {
	float t = TIME * flow_speed;
	float base_p = max(2.0, round(scale));
	vec2 uv = UV * base_p;

	// Domain-warped seamless churning flow
	vec2 flow_a = vec2(t * 0.42, -t * 0.28);
	vec2 flow_b = vec2(-t * 0.31, t * 0.37);

	float warp_x = fbm_tile(uv + flow_a, base_p);
	float warp_y = fbm_tile(uv + flow_b + vec2(3.7, 1.9), base_p);
	vec2 warped_uv = uv + (vec2(warp_x, warp_y) - 0.5) * 1.35;

	float n1 = fbm_tile(warped_uv + vec2(t * 0.18, t * 0.12), base_p);
	float n2 = fbm_tile(warped_uv * 2.0 - vec2(t * 0.24, -t * 0.15), base_p * 2.0);

	// Tight glowing fissure veins over dark deep crust so bloom stays refined
	float ridge = 1.0 - abs(n1 * 2.0 - 1.0);
	float veins = smoothstep(0.70, 0.96, ridge * 0.72 + n2 * 0.30);
	float core_hot = smoothstep(0.84, 0.99, veins + 0.08 * sin(t * 2.8 + n1 * 6.283185));

	vec3 base_col = mix(color_deep.rgb * 0.65, color_hot.rgb * 0.85, veins);
	vec3 incandescent = mix(color_hot.rgb, vec3(0.95, 0.98, 0.88), core_hot * 0.28);
	vec3 final_albedo = mix(base_col, incandescent, core_hot * 0.45);

	ALBEDO = final_albedo * (0.38 + 0.52 * veins);
	METALLIC = 0.08;
	ROUGHNESS = mix(0.88, 0.22, veins);
	SPECULAR = mix(0.22, 0.65, veins);
	EMISSION = incandescent * (veins * 0.62 + core_hot * 0.42) * emission_strength;
}
