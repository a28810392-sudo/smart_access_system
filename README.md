
# Smart Access System｜智慧門禁與出入紀錄系統

## 專案介紹

使用 ESP32 搭配 RC522 RFID 模組讀取卡片 UID，透過 Wi-Fi 將資料傳送至 Flask API，由 MySQL 資料庫判斷卡片的通行權限，並記錄每次感應結果。

另外建立網頁管理介面，方便管理使用者、修改白黑名單及查詢歷史門禁紀錄。

## 系統功能

- RFID 卡片 UID 讀取
- 白名單與黑名單驗證
- LED 異常通行警示
- REST API 資料傳輸
- MySQL 門禁紀錄儲存
- 使用者新增、查詢、修改及刪除
- 即時門禁監測
- 通行次數統計與圖表
- 歷史紀錄搜尋與篩選
- 響應式網頁介面

## 使用技術

| 分類 | 技術 |
| --- | --- |
| Hardware | ESP32、RC522、LED |
| Firmware | MicroPython |
| Communication | SPI、Wi-Fi、HTTP、JSON |
| Backend | Python、Flask、REST API |
| Database | MySQL、SQL |
| Frontend | HTML、CSS、JavaScript |
| Tools | VS Code、Thonny、XAMPP、phpMyAdmin |

## 系統架構

```mermaid
graph TD
    A[RFID Card] --> B[RC522]
    B -->|SPI| C[ESP32]
    C -->|HTTP POST| D[Flask API]
    D <-->|SQL| E[(MySQL)]
    D -->|JSON| C
    C --> F[LED]
    G[Dashboard] <-->|REST API| D
```

## 硬體接線

| Module | Pin | ESP32 |
| --- | --- | --- |
| RC522 | SDA | GPIO 5 |
| RC522 | SCK | GPIO 18 |
| RC522 | MOSI | GPIO 23 |
| RC522 | MISO | GPIO 19 |
| RC522 | RST | GPIO 22 |
| RC522 | IRQ | NC |
| RC522 | VCC | 3.3V |
| RC522 | GND | GND |
| LED | Anode | GPIO 4 |
| LED | Cathode | GND |

LED 串接 220Ω 限流電阻。

## API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| POST | /api/verify | 卡片身分驗證 |
| GET | /api/users | 查詢使用者 |
| POST | /api/users | 新增使用者 |
| PUT | /api/users/:id | 修改使用者 |
| DELETE | /api/users/:id | 刪除使用者 |
| GET | /api/logs | 查詢門禁紀錄 |
| GET | /api/stats | 查詢今日統計資料 |

## 資料庫設計

Database: `smart_access`

### users

- id
- uid
- name
- status
- created_at

### access_logs

- id
- uid
- name
- result
- reason
- access_time

## 專案結構

```text
smart-access-control-system/
├── firmware/
│   ├── main.py
│   └── mfrc522.py
├── templates/
│   └── index.html
├── static/
│   ├── style.css
│   └── script.js
├── screenshots/
├── app.py
├── database.py
├── schema.sql
├── requirements.txt
└── README.md
```

## 執行方式

### 1. 安裝套件

```bash
pip install -r requirements.txt
```

### 2. 建立資料庫

啟動 MySQL，透過 phpMyAdmin 匯入 `schema.sql`，並確認 `database.py` 的資料庫連線設定。

### 3. 啟動 Flask

```bash
python app.py
```

### 4. ESP32 設定

將 firmware 資料夾中的程式上傳至 ESP32。

修改 main.py 中的 Wi-Fi 設定及 API_URL，確認 ESP32 與電腦位於相同且可互通的區域網路。

### 5. 開啟管理介面

```text
http://localhost:5000/
```

## 專案成果

### Dashboard 管理介面

![Dashboard](screenshots/dashboard.png)

### RFID 硬體實作

![Hardware](screenshots/hardware.jpg)

### MySQL 門禁紀錄

![Database](screenshots/database.png)

### RFID 感應測試

![RFID Test](screenshots/rfid-test.png)

## 開發過程與學習心得

一開始先完成 RFID 卡片讀取及 LED 控制，再逐步加入 Wi-Fi、REST API 與 MySQL 資料庫，將原本寫在 ESP32 程式中的白黑名單改由後端統一管理。

開發過程中也遇到不同網段無法連線、伺服器 Port 設定及 API 測試等問題，透過分階段測試找出原因並完成整合。

透過這次實作，更了解硬體裝置、後端伺服器、資料庫與前端介面之間的資料傳輸方式。

## 目前限制

本專案為智慧門禁系統原型，主要用於學習與功能展示，尚未整合實體門鎖、管理員登入及 API 安全驗證，不建議直接用於正式門禁環境。
