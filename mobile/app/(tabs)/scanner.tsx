import { useRef, useState } from "react";
import { ActivityIndicator, Image, ScrollView, StyleSheet, Text, TextInput, TouchableOpacity, View } from "react-native";
import { CameraView, useCameraPermissions } from "expo-camera";
import * as ImagePicker from "expo-image-picker";
import { COLORS } from "../../src/theme";
import { mobileFetch } from "../../src/api/client";

export default function MobileScannerScreen() {
  const [permission, requestPermission] = useCameraPermissions();
  const cameraRef = useRef<CameraView>(null);
  const [showCamera, setShowCamera] = useState(false);
  const [imageUri, setImageUri] = useState<string | null>(null);
  const [hint, setHint] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any | null>(null);
  const [error, setError] = useState<string | null>(null);

  const openCamera = async () => {
    if (!permission?.granted) {
      const res = await requestPermission();
      if (!res.granted) {
        setError("Camera permission denied. Please choose an image from your gallery.");
        return;
      }
    }
    setShowCamera(true);
  };

  const snap = async () => {
    if (!cameraRef.current) return;
    const photo = await cameraRef.current.takePictureAsync({ quality: 0.8 });
    if (photo?.uri) {
      setImageUri(photo.uri);
      setShowCamera(false);
      setResult(null);
    }
  };

  const pickImage = async () => {
    const picked = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ["images"],
      quality: 0.8,
    });
    if (!picked.canceled && picked.assets[0]?.uri) {
      setImageUri(picked.assets[0].uri);
      setResult(null);
    }
  };

  const analyze = async () => {
    if (!imageUri) return;
    setLoading(true);
    setError(null);
    try {
      const fd = new FormData();
      fd.append("file", {
        uri: imageUri,
        name: hint ? `${hint.replace(/\s+/g, "_")}.jpg` : "waste_scan.jpg",
        type: "image/jpeg",
      } as any);
      if (hint.trim()) fd.append("item_hint", hint.trim());
      const res = await mobileFetch("/waste/scan", { method: "POST", body: fd });
      setResult(res);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ padding: 16, gap: 14 }}>
      <Text style={styles.title}>AI Waste Scanner</Text>
      <View style={styles.row}>
        <TouchableOpacity style={styles.btnPrimary} onPress={openCamera}>
          <Text style={styles.btnPrimaryText}>Open Camera</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.btnSecondary} onPress={pickImage}>
          <Text style={styles.btnSecondaryText}>Upload Gallery</Text>
        </TouchableOpacity>
      </View>

      {showCamera && (
        <View style={styles.cameraBox}>
          <CameraView ref={cameraRef} style={styles.camera} facing="back" />
          <TouchableOpacity style={styles.snapBtn} onPress={snap}>
            <Text style={styles.snapBtnText}>Capture Photo</Text>
          </TouchableOpacity>
        </View>
      )}

      {!showCamera && imageUri && (
        <Image source={{ uri: imageUri }} style={styles.preview} resizeMode="contain" />
      )}

      <TextInput
        value={hint}
        onChangeText={setHint}
        placeholder="Optional item hint (e.g., plastic bottle, battery)"
        style={styles.input}
      />

      <TouchableOpacity style={styles.analyzeBtn} onPress={analyze} disabled={!imageUri || loading}>
        {loading ? <ActivityIndicator color="#fff" /> : <Text style={styles.analyzeText}>Analyze Waste Item</Text>}
      </TouchableOpacity>

      {error && <Text style={styles.error}>{error}</Text>}

      {result && (
        <View style={styles.resultBox}>
          <Text style={styles.meta}>Mode: {result.inference_mode}</Text>
          {result.low_confidence_warning && (
            <Text style={styles.warn}>Low confidence — please confirm the category before disposal.</Text>
          )}
          {result.items.map((item: any) => (
            <View key={item.id} style={styles.itemCard}>
              <Text style={styles.itemTitle}>{item.detected_object}</Text>
              <Text style={styles.itemSub}>
                {item.suggested_bin} • {Math.round(item.confidence * 100)}% confidence
              </Text>
              {item.preparation_instructions.map((step: string, i: number) => (
                <Text key={i} style={styles.step}>• {step}</Text>
              ))}
              <Text style={styles.precaution}>Precaution: {item.disposal_precautions}</Text>
            </View>
          ))}
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.background },
  title: { fontSize: 22, fontWeight: "800", color: COLORS.primary },
  row: { flexDirection: "row", gap: 10 },
  btnPrimary: { flex: 1, backgroundColor: COLORS.primary, padding: 12, borderRadius: 12, alignItems: "center" },
  btnPrimaryText: { color: COLORS.white, fontWeight: "700" },
  btnSecondary: { flex: 1, backgroundColor: COLORS.secondaryBg, borderWidth: 1, borderColor: COLORS.border, padding: 12, borderRadius: 12, alignItems: "center" },
  btnSecondaryText: { color: COLORS.primary, fontWeight: "700" },
  cameraBox: { height: 320, borderRadius: 18, overflow: "hidden", backgroundColor: "#000" },
  camera: { flex: 1 },
  snapBtn: { backgroundColor: COLORS.accent, padding: 14, alignItems: "center" },
  snapBtnText: { color: COLORS.primary, fontWeight: "800" },
  preview: { width: "100%", height: 240, borderRadius: 16, backgroundColor: COLORS.white },
  input: { backgroundColor: COLORS.white, borderWidth: 1, borderColor: COLORS.border, borderRadius: 12, padding: 12 },
  analyzeBtn: { backgroundColor: COLORS.secondary, padding: 14, borderRadius: 14, alignItems: "center" },
  analyzeText: { color: COLORS.white, fontWeight: "800" },
  error: { color: COLORS.danger, fontSize: 13 },
  resultBox: { gap: 10 },
  meta: { fontSize: 12, color: COLORS.muted },
  warn: { backgroundColor: COLORS.warningBg, color: COLORS.warningText, padding: 10, borderRadius: 10, fontSize: 12 },
  itemCard: { backgroundColor: COLORS.secondaryBg, borderRadius: 16, padding: 14, gap: 6 },
  itemTitle: { fontSize: 16, fontWeight: "800", color: COLORS.primary },
  itemSub: { fontSize: 13, fontWeight: "600", color: COLORS.secondary },
  step: { fontSize: 13, color: COLORS.text },
  precaution: { fontSize: 12, color: COLORS.muted, marginTop: 4 },
});
