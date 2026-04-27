# Trompet — Strateji Kart Oyunu

## Original Problem Statement
"bu kodlarla web tabanlı bir oyunum var. bunu oluşturmanı istiyorum"
Kullanıcı, kendi yazdığı tam bir oyun kod tabanını (`New folder.zip`) sağladı ve bunun `/app` ortamında olduğu gibi çalışır hale getirilmesini istedi. İyileştirme veya değişiklik istenmedi.

## Architecture
- **Backend**: FastAPI + Motor (Async MongoDB) + Pydantic
  - `server.py` — REST API katmanı (`/api/game/*`, `/api/stats/*`)
  - `engine/models.py` — Card, Frontline, Player, GameState, Action veri modelleri
  - `engine/game.py` — Oyun kuralları, aksiyon doğrulama, kazanma koşulları
  - `engine/ai.py` — MCTS-heuristic bot (Normal zorluk)
- **Frontend**: React 19 + React Router + Tailwind + shadcn/ui + sonner
  - `MainMenu`, `GameBoard`, `RulesScreen`, `Leaderboard` ana ekranlar
  - `CardView`, `FrontlineView`, `OpponentArea`, `CenterArea`, `ActionPanel`,
    `GameLog`, `EndGameScreen`, `SuperAttackModal` oyun bileşenleri
- **DB**: MongoDB — `trompet_stats` koleksiyonu (oyun sonuçları, liderlik tablosu)

## Game Rules (Özet)
- 55 kartlık deste (52 standart + 2 joker + 1 trompet)
- 4 oyuncu (1 insan + 3 bot), her oyuncu 10 kartla başlar
- Komutan kartları (A, J, K, Q) cephe açar; ordu kartları (2-10) renk uyumlu cephelere eklenir
- Cephe toplamı 21 olduğunda **süper saldırı** tetiklenir
- Zayıf saldırı zinciri: A→J→K→Q→A
- Kazanma: Eli boşaltmak veya trompet çekildiğinde en yüksek cephe toplamı

## Implemented (2026-02)
- Tüm oyun motoru (kural doğrulama, aksiyon işleme, AI bot)
- 4 REST endpoint: `/api/game/new`, `/api/game/move`, `/api/game/bot-turn`, `/api/stats/*`
- Tam frontend (ana menü, oyun tahtası, kurallar, liderlik, ayarlar)
- 33 kart görseli + meyhane teması arka plan + arka plan müziği
- MongoDB liderlik tablosu (toplam oyun, galibiyet, kazanma oranı)
- Animasyonlu saldırı bildirimleri ve oyun log'u

## Status
- Backend & frontend supervisor altında çalışıyor
- `POST /api/game/new` doğrulandı: 4 oyuncu, doğru başlangıç durumu döndürüyor
- Ana menü ekran görüntüsü ile doğrulandı

## Backlog / Next
- P2: Easy / Hard AI zorluk seviyeleri
- P2: Online çok oyunculu mod
- P2: Replay sistemi
