import { useEffect, useState } from "react";
import { ScrollView, StyleSheet, Text, TouchableOpacity, View } from "react-native";
import { useRouter } from "expo-router";
import { COLORS } from "../../src/theme";
import { mobileFetch } from "../../src/api/client";

export default function MobileHomeScreen() {
  const router = useRouter();
  const [categories, setCategories] = useState<any[]>([]);

  useEffect(() => {
    mobileFetch<any[]>("/waste/categories").then(setCategories).catch(() => {});
  }, []);

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ padding: 16, gap: 16 }}>
      <View style={styles.hero}>
        <Text style={styles.tagline}>WASTEWISE • Turn Waste Into Worth.</Text>
        <Text style={styles.heroTitle}>Make Every Waste Decision Smarter.</Text>
        <Text style={styles.heroSubtitle}>
          Identify, segregate, recycle and manage waste with the power of AI.
        </Text>
        <View style={styles.ctaRow}>
          <TouchableOpacity style={styles.primaryCta} onPress={() => router.push("/(tabs)/scanner")}>
            <Text style={styles.primaryCtaText}>Scan Your Waste</Text>
          </TouchableOpacity>
          <TouchableOpacity style={styles.secondaryCta} onPress={() => router.push("/(tabs)/collections")}>
            <Text style={styles.secondaryCtaText}>Schedule Collection</Text>
          </TouchableOpacity>
        </View>
      </View>

      <Text style={styles.sectionTitle}>Waste Segregation Categories</Text>
      {categories.map((cat) => (
        <View key={cat.id} style={styles.card}>
          <View style={styles.cardHeader}>
            <Text style={styles.cardTitle}>{cat.name}</Text>
            <View style={[styles.badge, { backgroundColor: cat.bin_color || COLORS.secondary }]}>
              <Text style={styles.badgeText}>{cat.bin_label}</Text>
            </View>
          </View>
          <Text style={styles.cardDesc}>{cat.description}</Text>
        </View>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.background },
  hero: { backgroundColor: COLORS.primary, borderRadius: 24, padding: 20 },
  tagline: { color: "#A3E635", fontSize: 12, fontWeight: "700", marginBottom: 6 },
  heroTitle: { color: COLORS.white, fontSize: 24, fontWeight: "800", lineHeight: 30 },
  heroSubtitle: { color: "#D1FAE5", fontSize: 14, marginTop: 8, lineHeight: 20 },
  ctaRow: { flexDirection: "row", gap: 10, marginTop: 16, flexWrap: "wrap" },
  primaryCta: { backgroundColor: COLORS.accent, paddingHorizontal: 16, paddingVertical: 12, borderRadius: 14 },
  primaryCtaText: { color: COLORS.primary, fontWeight: "800", fontSize: 14 },
  secondaryCta: { borderColor: "rgba(255,255,255,0.3)", borderWidth: 1, paddingHorizontal: 16, paddingVertical: 12, borderRadius: 14 },
  secondaryCtaText: { color: COLORS.white, fontWeight: "600", fontSize: 14 },
  sectionTitle: { fontSize: 18, fontWeight: "800", color: COLORS.primary },
  card: { backgroundColor: COLORS.white, borderRadius: 18, padding: 14, borderWidth: 1, borderColor: COLORS.border },
  cardHeader: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", gap: 8 },
  cardTitle: { fontSize: 15, fontWeight: "700", color: COLORS.text, flex: 1 },
  badge: { paddingHorizontal: 10, paddingVertical: 4, borderRadius: 12 },
  badgeText: { color: COLORS.white, fontSize: 10, fontWeight: "700" },
  cardDesc: { color: COLORS.muted, fontSize: 13, marginTop: 6 },
});
