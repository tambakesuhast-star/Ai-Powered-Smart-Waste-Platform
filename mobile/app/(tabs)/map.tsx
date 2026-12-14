import { useEffect, useState } from "react";
import { ScrollView, StyleSheet, Text, TextInput, TouchableOpacity, View } from "react-native";
import MapView, { Marker } from "react-native-maps";
import * as Location from "expo-location";
import { COLORS } from "../../src/theme";
import { mobileFetch } from "../../src/api/client";

export default function MobileMapScreen() {
  const [city, setCity] = useState("");
  const [facilities, setFacilities] = useState<any[]>([]);
  const [region, setRegion] = useState({
    latitude: 12.9716,
    longitude: 77.5946,
    latitudeDelta: 0.12,
    longitudeDelta: 0.12,
  });

  const loadFacilities = async (lat?: number, lng?: number) => {
    const params = new URLSearchParams();
    if (city.trim()) params.set("city", city.trim());
    if (lat !== undefined && lng !== undefined) {
      params.set("lat", String(lat));
      params.set("lng", String(lng));
    }
    const data = await mobileFetch<any[]>(`/facilities?${params.toString()}`);
    setFacilities(data);
    if (data[0]) {
      setRegion((r) => ({ ...r, latitude: data[0].latitude, longitude: data[0].longitude }));
    }
  };

  useEffect(() => {
    loadFacilities().catch(() => {});
  }, []);

  const useMyLocation = async () => {
    const { status } = await Location.requestForegroundPermissionsAsync();
    if (status !== "granted") return;
    const loc = await Location.getCurrentPositionAsync({});
    setRegion({
      latitude: loc.coords.latitude,
      longitude: loc.coords.longitude,
      latitudeDelta: 0.08,
      longitudeDelta: 0.08,
    });
    await loadFacilities(loc.coords.latitude, loc.coords.longitude);
  };

  return (
    <View style={styles.container}>
      <View style={styles.filterBar}>
        <TextInput
          value={city}
          onChangeText={setCity}
          placeholder="Search city or PIN..."
          style={styles.input}
          onSubmitEditing={() => void loadFacilities()}
        />
        <TouchableOpacity style={styles.locBtn} onPress={useMyLocation}>
          <Text style={styles.locText}>Near Me</Text>
        </TouchableOpacity>
      </View>

      <MapView style={styles.map} region={region}>
        {facilities.map((f) => (
          <Marker
            key={f.id}
            coordinate={{ latitude: f.latitude, longitude: f.longitude }}
            title={f.name}
            description={`${f.address} (${f.verification_status})`}
          />
        ))}
      </MapView>

      <ScrollView style={styles.list} contentContainerStyle={{ padding: 12, gap: 10 }}>
        {facilities.map((f) => (
          <View key={f.id} style={styles.card}>
            <Text style={styles.name}>{f.name}</Text>
            <Text style={styles.meta}>{f.address} • {f.verification_status}</Text>
            <Text style={styles.source}>Source: {f.source}</Text>
          </View>
        ))}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.background },
  filterBar: { flexDirection: "row", gap: 8, padding: 12, backgroundColor: COLORS.white },
  input: { flex: 1, borderWidth: 1, borderColor: COLORS.border, borderRadius: 10, paddingHorizontal: 10, paddingVertical: 8 },
  locBtn: { backgroundColor: COLORS.primary, paddingHorizontal: 14, justifyContent: "center", borderRadius: 10 },
  locText: { color: COLORS.white, fontWeight: "700", fontSize: 12 },
  map: { height: 240, width: "100%" },
  list: { flex: 1 },
  card: { backgroundColor: COLORS.white, padding: 12, borderRadius: 14, borderWidth: 1, borderColor: COLORS.border },
  name: { fontWeight: "700", color: COLORS.primary, fontSize: 14 },
  meta: { color: COLORS.text, fontSize: 12, marginTop: 2 },
  source: { color: COLORS.muted, fontSize: 11, marginTop: 2 },
});
