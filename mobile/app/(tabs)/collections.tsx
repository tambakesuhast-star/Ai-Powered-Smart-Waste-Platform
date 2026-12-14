import { useEffect, useState } from "react";
import { ScrollView, StyleSheet, Text, TextInput, TouchableOpacity, View } from "react-native";
import * as Notifications from "expo-notifications";
import { COLORS } from "../../src/theme";
import { mobileFetch } from "../../src/api/client";

export default function MobileCollectionsScreen() {
  const [slots, setSlots] = useState<any[]>([]);
  const [selectedSlotId, setSelectedSlotId] = useState<string>("");
  const [address, setAddress] = useState("");
  const [city, setCity] = useState("Bengaluru");
  const [pinCode, setPinCode] = useState("560038");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  useEffect(() => {
    mobileFetch<any[]>("/collections/slots")
      .then((res) => {
        setSlots(res);
        if (res[0]) setSelectedSlotId(res[0].id);
      })
      .catch(() => {});
  }, []);

  const schedulePickup = async () => {
    if (!selectedSlotId || !address.trim()) return;
    try {
      const created = await mobileFetch<any>("/collections", {
        method: "POST",
        body: JSON.stringify({
          slot_id: selectedSlotId,
          pickup_address: address,
          city,
          pin_code: pinCode,
          items: [{ waste_category: "Recyclable materials", estimated_quantity_kg: 5 }],
        }),
      });
      setStatusMsg(`Scheduled! Tracking code: ${created.tracking_code}`);
      const perm = await Notifications.requestPermissionsAsync();
      if (perm.status === "granted") {
        await Notifications.scheduleNotificationAsync({
          content: {
            title: "WasteWise Pickup Scheduled",
            body: `Tracking code ${created.tracking_code} for ${created.preferred_date}.`,
          },
          trigger: null,
        });
      }
    } catch (err: any) {
      setStatusMsg(err.message);
    }
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ padding: 16, gap: 12 }}>
      <Text style={styles.title}>Schedule Waste Collection</Text>
      <Text style={styles.sub}>Only configured provider slots are displayed below.</Text>

      {slots.map((s) => (
        <TouchableOpacity
          key={s.id}
          onPress={() => setSelectedSlotId(s.id)}
          style={[styles.slot, selectedSlotId === s.id && styles.slotActive]}
        >
          <Text style={styles.slotTitle}>{s.slot_date} • {s.time_window}</Text>
          <Text style={styles.slotMeta}>{s.provider_name} ({s.zone}) — {s.remaining_capacity} left</Text>
        </TouchableOpacity>
      ))}

      <TextInput value={address} onChangeText={setAddress} placeholder="Pickup address" style={styles.input} />
      <View style={{ flexDirection: "row", gap: 8 }}>
        <TextInput value={city} onChangeText={setCity} placeholder="City" style={[styles.input, { flex: 1 }]} />
        <TextInput value={pinCode} onChangeText={setPinCode} placeholder="PIN" style={[styles.input, { flex: 1 }]} />
      </View>

      <TouchableOpacity style={styles.btn} onPress={schedulePickup}>
        <Text style={styles.btnText}>Confirm Pickup</Text>
      </TouchableOpacity>

      {statusMsg && <Text style={styles.notice}>{statusMsg}</Text>}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.background },
  title: { fontSize: 22, fontWeight: "800", color: COLORS.primary },
  sub: { fontSize: 12, color: COLORS.muted },
  slot: { backgroundColor: COLORS.white, padding: 12, borderRadius: 14, borderWidth: 1, borderColor: COLORS.border },
  slotActive: { borderColor: COLORS.primary, borderWidth: 2, backgroundColor: COLORS.secondaryBg },
  slotTitle: { fontWeight: "700", color: COLORS.primary },
  slotMeta: { fontSize: 12, color: COLORS.muted, marginTop: 2 },
  input: { backgroundColor: COLORS.white, borderWidth: 1, borderColor: COLORS.border, borderRadius: 12, padding: 12 },
  btn: { backgroundColor: COLORS.primary, padding: 14, borderRadius: 14, alignItems: "center" },
  btnText: { color: COLORS.white, fontWeight: "800" },
  notice: { backgroundColor: COLORS.secondaryBg, padding: 12, borderRadius: 12, color: COLORS.primary, fontWeight: "600" },
});
