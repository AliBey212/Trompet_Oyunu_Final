import React, { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, useNavigate } from 'react-router-dom';
import '@/App.css';
import MainMenu from './components/MainMenu';
import GameBoard from './components/GameBoard';
import RulesScreen from './components/RulesScreen';
import Leaderboard from './components/Leaderboard';
import { Toaster } from 'sonner';

function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<MainMenu />} />
          <Route path="/game" element={<GameBoard />} />
          <Route path="/rules" element={<RulesScreen />} />
          <Route path="/leaderboard" element={<Leaderboard />} />
        </Routes>
      </BrowserRouter>
      <Toaster position="top-center" theme="dark" richColors closeButton />
    </div>
  );
}

export default App;
