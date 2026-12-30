shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;

uniform int biome_type = 0; // 0 = Magma Ash, 1 = Hive Acid, 2 = Imperial Basilica, 3 = Warp Sanctum
uniform float rot_speed = 0.08;
uniform float unlocked_mix = 1.0;
uniform float selected_boost = 0.0;

varying vec3 v_local_pos;

float hash3(vec3 p) {
	p = fract(p * 0.3183099 + vec3(0.1, 0.2, 0.3));
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float noise3(vec3 x) {
	vec3 i = floor(x);
	vec3 f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	float n000 = hash3(i + vec3(0.0, 0.0, 0.0));
	float n100 = hash3(i + vec3(1.0, 0.0, 0.0));
	float n010 = hash3(i + vec3(0.0, 1.0, 0.0));
	float n110 = hash3(i + vec3(1.0, 1.0, 0.0));
	float n001 = hash3(i + vec3(0.0, 0.0, 1.0));
	float n101 = hash3(i + vec3(1.0, 0.0, 1.0));
	float n011 = hash3(i + vec3(0.0, 1.0, 1.0));
	float n111 = hash3(i + vec3(1.0, 1.0, 1.0));
	float nx00 = mix(n000, n100, f.x);
	float nx10 = mix(n010, n110, f.x);
	float nx01 = mix(n001, n101, f.x);
	float nx11 = mix(n011, n111, f.x);
	float nxy0 = mix(nx00, nx10, f.y);
	float nxy1 = mix(nx01, nx11, f.y);
	return mix(nxy0, nxy1, f.z);
}

float fbm(vec3 p) {
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 4; i++) {
		v += a * noise3(p);
		p = p * 2.06 + vec3(1.7, -1.2, 0.9);
		a *= 0.5;
	}
	return v;
}

void vertex() {
	v_local_pos = normalize(VERTEX);
}

void fragment() {
	float a = TIME * rot_speed;
	float ca = cos(a);
	float sa = sin(a);
	vec3 p = v_local_pos;
	vec3 rp = vec3(p.x * ca - p.z * sa, p.y, p.x * sa + p.z * ca);

	float n1 = fbm(rp * 2.9);
	float n2 = fbm(rp * 6.2 + vec3(3.1, n1 * 1.4, -2.0));
	float swirl = fbm(vec3(rp.x * 2.4 + sin(rp.y * 5.0 + TIME * 0.14) * 0.65, rp.y * 4.5, rp.z * 2.4));

	vec3 albedo = vec3(0.2);
	vec3 glow = vec3(0.0);
	vec3 atmo_col = vec3(0.35, 0.85, 1.0);
	float rough = 0.72;

	if (biome_type == 0) {
		// Ashen Landing: dark volcanic basalt crust + vivid glowing molten lava veins
		vec3 crust = mix(vec3(0.04, 0.025, 0.022), vec3(0.16, 0.07, 0.045), smoothstep(0.28, 0.78, n1));
		float vein = 1.0 - abs(n2 * 2.0 - 1.0);
		float lava = pow(smoothstep(0.72, 0.94, vein), 1.8);
		float caldera = smoothstep(0.68, 0.86, n1) * smoothstep(0.50, 0.82, n2);
		albedo = mix(crust, vec3(0.85, 0.24, 0.04), lava * 0.55 + caldera * 0.45);
		glow = vec3(1.0, 0.28, 0.04) * (lava * 1.15 + caldera * 0.85);
		atmo_col = vec3(1.0, 0.36, 0.10);
		rough = mix(0.88, 0.38, lava);
	} else if (biome_type == 1) {
		// Hive Catacombs: deep jade-emerald cloud bands + hive trenches + subtle bio glow
		vec3 trench = vec3(0.02, 0.07, 0.04);
		vec3 cloud = mix(vec3(0.06, 0.22, 0.11), vec3(0.20, 0.48, 0.22), smoothstep(0.32, 0.78, swirl));
		float bio = smoothstep(0.68, 0.88, n2) * smoothstep(0.48, 0.78, n1);
		albedo = mix(trench, cloud, smoothstep(0.24, 0.66, n1));
		glow = vec3(0.18, 0.92, 0.34) * bio * 0.85;
		atmo_col = vec3(0.20, 0.88, 0.38);
		rough = 0.66;
	} else if (biome_type == 2) {
		// Gothic Basilica: deep slate-steel oceans + aged ivory-bronze continents + gold city lights
		float land = smoothstep(0.46, 0.62, n1);
		vec3 sea = mix(vec3(0.03, 0.05, 0.09), vec3(0.07, 0.10, 0.16), n2);
		vec3 cont = mix(vec3(0.22, 0.18, 0.13), vec3(0.46, 0.40, 0.29), smoothstep(0.35, 0.85, n2));
		float lights = land * smoothstep(0.70, 0.88, n2);
		albedo = mix(sea, cont, land);
		glow = vec3(1.0, 0.76, 0.26) * lights * 0.75;
		atmo_col = vec3(0.92, 0.74, 0.32);
		rough = mix(0.32, 0.84, land);
	} else {
		// Warp Sanctum: deep obsidian-violet sphere + moody magenta warp storm ribbons
		vec3 abyss = vec3(0.04, 0.015, 0.08);
		vec3 storm = mix(vec3(0.20, 0.05, 0.34), vec3(0.56, 0.14, 0.68), smoothstep(0.30, 0.82, swirl));
		float rift = pow(smoothstep(0.64, 0.92, 1.0 - abs(n2 * 2.0 - 1.0)), 1.6);
		albedo = mix(abyss, storm, smoothstep(0.28, 0.72, n1));
		glow = vec3(0.86, 0.18, 0.96) * (rift * 1.1 + smoothstep(0.70, 0.92, swirl) * 0.32);
		atmo_col = vec3(0.72, 0.24, 0.96);
		rough = 0.60;
	}

	float ndv = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	float fresnel = pow(1.0 - ndv, 3.2);
	float dim = mix(0.55, 1.0, clamp(unlocked_mix, 0.0, 1.0));
	float boost = 1.0 + selected_boost * 0.28;

	ALBEDO = albedo * dim;
	ROUGHNESS = rough;
	METALLIC = (biome_type == 2) ? 0.26 : 0.08;
	EMISSION = glow * dim * boost + atmo_col * fresnel * (0.58 + selected_boost * 0.42) * mix(0.58, 1.0, unlocked_mix);
}
