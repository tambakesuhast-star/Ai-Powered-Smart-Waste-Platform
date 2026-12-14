import { BrowserRouter, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider } from "./context/AuthContext";
import { LanguageProvider } from "./context/LanguageContext";
import AppShell from "./components/AppShell";
import HomePage from "./pages/HomePage";
import ScannerPage from "./pages/ScannerPage";
import SegregationPage from "./pages/SegregationPage";
import CollectionsPage from "./pages/CollectionsPage";
import RecyclingMapPage from "./pages/RecyclingMapPage";
import MarketplacePage from "./pages/MarketplacePage";
import CommunityPage from "./pages/CommunityPage";
import EducationPage from "./pages/EducationPage";
import ActivityPage from "./pages/ActivityPage";
import ProfilePage from "./pages/ProfilePage";
import CollectorPortalPage from "./pages/portals/CollectorPortalPage";
import MunicipalPortalPage from "./pages/portals/MunicipalPortalPage";
import BusinessPortalPage from "./pages/portals/BusinessPortalPage";
import AdminPortalPage from "./pages/portals/AdminPortalPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 1,
    },
  },
});

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <LanguageProvider>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/portal/collector" element={<CollectorPortalPage />} />
              <Route path="/portal/municipal" element={<MunicipalPortalPage />} />
              <Route path="/portal/business" element={<BusinessPortalPage />} />
              <Route path="/portal/admin" element={<AdminPortalPage />} />
              <Route
                path="*"
                element={
                  <AppShell>
                    <Routes>
                      <Route path="/" element={<HomePage />} />
                      <Route path="/scanner" element={<ScannerPage />} />
                      <Route path="/segregation" element={<SegregationPage />} />
                      <Route path="/collections" element={<CollectionsPage />} />
                      <Route path="/map" element={<RecyclingMapPage />} />
                      <Route path="/marketplace" element={<MarketplacePage />} />
                      <Route path="/community" element={<CommunityPage />} />
                      <Route path="/education" element={<EducationPage />} />
                      <Route path="/activity" element={<ActivityPage />} />
                      <Route path="/profile" element={<ProfilePage />} />
                    </Routes>
                  </AppShell>
                }
              />
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </LanguageProvider>
    </QueryClientProvider>
  );
}
