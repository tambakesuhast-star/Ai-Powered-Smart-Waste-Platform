import { useState } from "react";
import { ScrollView, StyleSheet, Text, TextInput, TouchableOpacity, View } from "react-native";
import { COLORS } from "../../src/theme";
import { LANGUAGES } from "../../src/i18n";
import { mobileFetch, setTokens } from "../../src/api/client";

export default function MobileMoreScreen() {
  const [email, setEmail] = useState("citizen@wastewise.in");
  const [password, setPassword] = useState("WasteWise@2026");
  const [userName, setUserName] = useState<string | null>(null);
  const [aiQuery, setAiQuery] = useState("");
  const [aiReply, setAiReply] = useState<string | null>(null);
  const [lang, setLang] = useState("en");

  const signIn = async () => {
    const res = await mobileFetch<any>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    await setTokens(res.access_token, res.refresh_token);
    setUserName(res.user.full_name);
  };

  const askAI = async () => {
    if (!aiQuery.trim()) return;
    const res = await mobileFetch<any>("/ai/chat", {
      method: "POST",
      body: JSON.stringify({ message: aiQuery, language: lang }),
    });
    setAiReply(res.reply);
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ padding: 16, gap: 16 }}>
      <View style={styles.card}>
        <Text style={styles.title}>Account & SecureStore Auth</Text>
        {userName ? (
          <Text style={styles.signedIn}>Signed in as {userName}</Text>
        ) : (
          <View style={{ gap: 8 }}>
            <TextInput value={email} onChangeText={setEmail} placeholder="Email" style={styles.input} />
            <TextInput value={password} onChangeText={setPassword} placeholder="Password" secureTextEntry style={styles.input} />
            <TouchableOpacity style={styles.btn} onPress={signIn}>
              <Text style={styles.btnText}>Sign In (SecureStore JWT)</Text>
            </TouchableOpacity>
          </View>
        )}
      </View>

      <View style={styles.card}>
        <Text style={styles.title}>WasteWise AI Assistant</Text>
        <TextInput
          value={aiQuery}
          onChangeText={setAiQuery}
          placeholder="Ask about batteries, composting, e-waste..."
          style={styles.input}
        />
        <TouchableOpacity style={styles.btn} onPress={askAI}>
          <Text style={styles.btnText}>Ask WasteWise AI</Text>
        </TouchableOpacity>
        {aiReply && <Text style={styles.reply}>{aiReply}</Text>}
      </View>

      <View style={styles.card}>
        <Text style={styles.title}>Language (10 Indian Languages)</Text>
        <View style={styles.langWrap}>
          {LANGUAGES.map((l) => (
            <TouchableOpacity
              key={l.code}
              onPress={() => setLang(l.code)}
              style={[styles.langChip, lang === l.code && styles.langChipActive]}
            >
              <Text style={[styles.langText, lang === l.code && { color: COLORS.white }]}>{l.label}</Text>
            </TouchableOpacity>
          ))}
        </View>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.background },
  card: { backgroundColor: COLORS.white, borderRadius: 18, padding: 16, borderWidth: 1, borderColor: COLORS.border, gap: 10 },
  title: { fontSize: 16, fontWeight: "800", color: COLORS.primary },
  signedIn: { color: COLORS.secondary, fontWeight: "700" },
  input: { borderWidth: 1, borderColor: COLORS.border, borderRadius: 10, padding: 10 },
  btn: { backgroundColor: COLORS.primary, padding: 12, borderRadius: 12, alignItems: "center" },
  btnText: { color: COLORS.white, fontWeight: "700" },
  reply: { backgroundColor: COLORS.secondaryBg, padding: 12, borderRadius: 12, fontSize: 13, color: COLORS.text },
  langWrap: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  langChip: { paddingHorizontal: 10, paddingVertical: 6, borderRadius: 14, backgroundColor: COLORS.secondaryBg },
  langChipActive: { backgroundColor: COLORS.primary },
  langText: { fontSize: 12, color: COLORS.primary, fontWeight: "600" },
});
