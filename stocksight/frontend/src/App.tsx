import { useEffect } from 'react';
import { BrowserRouter as Router, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import Layout from './components/Layout';
import ProtectedRoute from './components/ProtectedRoute';
import { AuthProvider } from './context/AuthContext';
import { PreferencesProvider } from './context/PreferencesContext';
import { hasSeenIntro } from './lib/intro';
import About from './pages/About';
import Contact from './pages/Contact';
import Dashboard from './pages/Dashboard';
import Home from './pages/Home';
import Intro from './pages/Intro';
import Login from './pages/Login';
import NotFound from './pages/NotFound';
import Predictions from './pages/Predictions';
import Register from './pages/Register';
import Settings from './pages/Settings';
import StockDetail from './pages/StockDetail';

/**
 * What "/" shows. The first time it's reached after opening the app (or after
 * logging out) it hands over to the scroll intro; otherwise it's the home page.
 * Read on every render so logging out and landing back on "/" replays it.
 */
function HomeOrIntro() {
  return hasSeenIntro() ? <Home /> : <Navigate to="/intro" replace />;
}

function ScrollToTop() {
  const { pathname } = useLocation();
  useEffect(() => {
    if (!window.location.hash) window.scrollTo(0, 0);
  }, [pathname]);
  return null;
}

function App() {
  return (
    <AuthProvider>
      <PreferencesProvider>
        <Router>
          <ScrollToTop />
          <Routes>
            {/* Full-screen takeover: deliberately outside <Layout> so there is no nav or footer. */}
            <Route path="/intro" element={<Intro />} />
            <Route element={<Layout />}>
              <Route path="/" element={<HomeOrIntro />} />
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/predictions" element={<Predictions />} />
              <Route path="/stock/:ticker" element={<StockDetail />} />
              <Route path="/settings" element={<Settings />} />
              <Route path="/account" element={<ProtectedRoute><Navigate to="/settings?tab=account" replace /></ProtectedRoute>} />
              <Route path="/login" element={<Login />} />
              <Route path="/register" element={<Register />} />
              <Route path="/about" element={<About />} />
              <Route path="/contact" element={<Contact />} />
              {/* old routes from the previous version */}
              <Route path="/features" element={<Navigate to="/dashboard" replace />} />
              <Route path="/demo" element={<Navigate to="/dashboard" replace />} />
              <Route path="*" element={<NotFound />} />
            </Route>
          </Routes>
        </Router>
      </PreferencesProvider>
    </AuthProvider>
  );
}

export default App;
