import React from 'react';
import { useNavigate } from 'react-router-dom';
import { sfx } from '../audio';

export default function RulesScreen() {
  const navigate = useNavigate();
  return (
    <div className="battlefield-bg min-h-screen py-10 px-4">
      <div className="max-w-3xl mx-auto panel-brass p-8" data-testid="rules-screen">
        <div className="flex items-center justify-between mb-6">
          <button onClick={() => { sfx.buttonClick(); navigate('/'); }} className="btn-ghost">← Menü</button>
          <h1 className="font-display text-3xl text-[var(--brass)]">Trompet Kuralları</h1>
          <div className="w-10" />
        </div>

        <div className="space-y-5 text-[var(--text-muted)] text-sm leading-relaxed">
          <section>
            <h2 className="font-display text-lg text-[var(--text)] mb-2">Deste & Dağıtım</h2>
            <p>55 kart: 52 standart (A, J, K, Q ve 2-10; her renkten 2'şer kopya) + 2 Joker + 1 Trompet kartı. 4 oyuncuya 10'ar kart dağıtılır. Kalan 14 kart Trompet'in soluna ve sağına 7'şer yüzleri kapalı olarak konur.</p>
          </section>

          <section>
            <h2 className="font-display text-lg text-[var(--text)] mb-2">Cephe (Mevzi) Kurma</h2>
            <ul className="list-disc pl-6 space-y-1">
              <li>Bir cephe = 1 Komutan (A, J, K, Q veya Joker) + sıralı ordu kartları (2-10).</li>
              <li>En fazla <strong>3 cephe</strong> açılabilir.</li>
              <li>Ordu kartı komutanla <strong>aynı renkte</strong> olmalı.</li>
              <li>Yeni eklenen ordu kartı, son kartla <strong>eşit veya büyük</strong> olmalı.</li>
              <li>Toplam birlik <strong>21'i geçemez</strong>.</li>
            </ul>
          </section>

          <section>
            <h2 className="font-display text-lg text-[var(--text)] mb-2">Saldırılar</h2>
            <p><strong>Zayıf Saldırı:</strong> Komutan zinciri A → J → K → Q → A. Saldıran cephenin gücü savunandan büyük olmalı. Saldıran son ordu kartını sürgüne gönderir; savunan cephe tamamen yıkılır ve kaybettiği kart kadar yeni kart çeker.</p>
            <p><strong>Süper Saldırı:</strong> Cephen tam <strong>21</strong>'e ulaşırsa zorunlu olarak tetiklenir. Herhangi bir rakip cepheye saldırabilir; rakip cephe tamamen yıkılır, senin ordun da yok olur (komutan kalır). Süper saldırı turunu yakmaz.</p>
          </section>

          <section>
            <h2 className="font-display text-lg text-[var(--text)] mb-2">Joker Kuralları</h2>
            <p><strong>Komutan olarak Joker:</strong> Sadece kendi rengiyle aynı renkteki ordular eklenebilir. Bu cephe yalnızca <strong>Süper Saldırı</strong> yapabilir ve sadece <strong>Süper Saldırı</strong> ile saldırılabilir.</p>
            <p><strong>Ordu olarak Joker:</strong> Değeri esnektir. Aralığı = [önceki kart değeri … sonraki kart değeri]. Saldırı/savunmada en yüksek değeri alır; yeni kart eklenirken ise en düşük değeri kullanılarak 21 kontrolü yapılır.</p>
          </section>

          <section>
            <h2 className="font-display text-lg text-[var(--text)] mb-2">Hamleler</h2>
            <ul className="list-disc pl-6 space-y-1">
              <li><strong>Kart Çek:</strong> Sol, sağ veya sürgün destesinden bir kart al.</li>
              <li><strong>Cephe Aç:</strong> Komutan veya joker oyna.</li>
              <li><strong>Ordu Yerleştir:</strong> Cepheye ordu kartı ekle.</li>
              <li><strong>Sürgün:</strong> Cepheden son eklenen kartı sürgün destesine gönder.</li>
              <li><strong>Saldırı:</strong> Kendi cephene tıkla, ardından rakip cepheyi seç.</li>
            </ul>
          </section>

          <section>
            <h2 className="font-display text-lg text-[var(--text)] mb-2">Kazanma Koşulları</h2>
            <ul className="list-disc pl-6 space-y-1">
              <li><strong>Eli boşalt:</strong> Elindeki tüm kartları oynayan ilk oyuncu kazanır.</li>
              <li><strong>Trompet Çekme:</strong> Sol ve sağ desteler bittiğinde Trompet kartı çekilir; en yüksek toplam cephe gücüne sahip oyuncu kazanır.</li>
            </ul>
          </section>
        </div>
      </div>
    </div>
  );
}
