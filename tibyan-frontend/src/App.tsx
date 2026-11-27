import React, { useState, useEffect } from 'react';
import { Header } from './components/common/Header';
import { DisclaimerBanner } from './components/common/DisclaimerBanner';
import { Footer } from './components/common/Footer';
import { AuthModal } from './components/common/AuthModal';
import { LoginGate } from './components/common/LoginGate';

import { LandingPage } from './pages/LandingPage';
import { TreeViewPage } from './pages/TreeViewPage';
import { DashboardPage } from './pages/DashboardPage';
import { AdminPage } from './pages/AdminPage';

import { useAuthStore } from './store/useAuthStore';
import { useTreeStore } from './store/useTreeStore';

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'home' | 'tree' | 'dashboard' | 'admin'>('home');
  const [isAuthModalOpen, setIsAuthModalOpen] = useState(false);

  const { checkSession, user, initialized } = useAuthStore();
  const openAuth = () => setIsAuthModalOpen(true);
  const { fetchTree } = useTreeStore();

  useEffect(() => {
    checkSession();
  }, [checkSession]);

  const handleOpenTreeFromDashboard = async (treeId: string) => {
    await fetchTree(treeId);
    setActiveTab('tree');
  };

  return (
    <div className="min-h-screen flex flex-col bg-tibyan-navy text-slate-100 font-cairo">
      {/* Top Permanent Religious Disclaimer */}
      <DisclaimerBanner />

      {/* Main Header with Logo, Navigation & Madhhab Selector */}
      <Header
        onOpenAuth={() => setIsAuthModalOpen(true)}
        activeTab={activeTab}
        setActiveTab={setActiveTab}
      />

      {/* Main Page View */}
      <main className="flex-1">
        {activeTab === 'home' && (
          <LandingPage onStartExploring={() => setActiveTab('tree')} />
        )}
        {activeTab !== 'home' && !initialized && (
          <p className="text-center text-xs text-slate-400 py-20">جاري التحقق من الجلسة...</p>
        )}
        {activeTab !== 'home' && initialized && !user && <LoginGate onLogin={openAuth} />}
        {initialized && user && activeTab === 'tree' && <TreeViewPage />}
        {initialized && user && activeTab === 'dashboard' && (
          <DashboardPage onOpenTree={handleOpenTreeFromDashboard} />
        )}
        {initialized && user && activeTab === 'admin' && (
          user.is_admin
            ? <AdminPage />
            : <LoginGate onLogin={openAuth} message="هذه الصفحة للمسؤولين فقط. سجّل بحساب مسؤول." />
        )}
      </main>

      {/* Footer */}
      <Footer />

      {/* Auth Modal (Login / Sign Up / Google OAuth) */}
      <AuthModal
        isOpen={isAuthModalOpen}
        onClose={() => setIsAuthModalOpen(false)}
      />
    </div>
  );
};

export default App;
