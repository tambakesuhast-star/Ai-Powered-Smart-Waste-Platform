import { Tabs } from "expo-router";
import { Text } from "react-native";
import { COLORS } from "../../src/theme";

export default function TabsLayout() {
  return (
    <Tabs
      screenOptions={{
        headerStyle: { backgroundColor: COLORS.primary },
        headerTintColor: COLORS.white,
        tabBarActiveTintColor: COLORS.primary,
        tabBarInactiveTintColor: COLORS.muted,
        tabBarStyle: { backgroundColor: COLORS.white, borderTopColor: COLORS.border },
      }}
    >
      <Tabs.Screen
        name="index"
        options={{
          title: "Home",
          tabBarIcon: ({ color }) => <Text style={{ color, fontSize: 16 }}>🌿</Text>,
        }}
      />
      <Tabs.Screen
        name="scanner"
        options={{
          title: "AI Scanner",
          tabBarIcon: ({ color }) => <Text style={{ color, fontSize: 16 }}>📷</Text>,
        }}
      />
      <Tabs.Screen
        name="collections"
        options={{
          title: "Collections",
          tabBarIcon: ({ color }) => <Text style={{ color, fontSize: 16 }}>🚚</Text>,
        }}
      />
      <Tabs.Screen
        name="map"
        options={{
          title: "Map",
          tabBarIcon: ({ color }) => <Text style={{ color, fontSize: 16 }}>📍</Text>,
        }}
      />
      <Tabs.Screen
        name="more"
        options={{
          title: "More",
          tabBarIcon: ({ color }) => <Text style={{ color, fontSize: 16 }}>⚡</Text>,
        }}
      />
    </Tabs>
  );
}
