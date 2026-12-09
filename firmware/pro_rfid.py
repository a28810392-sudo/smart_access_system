from machine import Pin
from mfrc522 import MFRC522
import network
import time
import urequests
import ujson

# =========================
# Wi-Fi 與 API 設定
# =========================

WIFI_SSID = "YOUR_WIFI_SSID"
WIFI_PASS = "YOUR_WIFI_PASSWORD"

API_URL = "http://YOUR_SERVER_IP:5000/api/verify"
# =========================
# Wi-Fi 連線
# =========================

def connect_wifi():

    wifi = network.WLAN(network.STA_IF)
    wifi.active(True)

    if not wifi.isconnected():

        print("正在連接 Wi-Fi...")
        wifi.connect(WIFI_SSID, WIFI_PASS)

        for i in range(20):

            if wifi.isconnected():
                break

            time.sleep(1)

    if wifi.isconnected():

        print("Wi-Fi 連線成功")
        print("ESP32 IP:", wifi.ifconfig()[0])

    else:

        print("Wi-Fi 連線失敗")

    return wifi


wifi = connect_wifi()

# =========================
# RFID 模組
# =========================

rfid = MFRC522(
    sck=18,
    mosi=23,
    miso=19,
    rst=22,
    cs=5
)

# 紅色 LED
led = Pin(4, Pin.OUT)
led.off()

# =========================
# API 門禁驗證
# =========================

def verify_card(uid):

    response = None

    try:

        if not wifi.isconnected():
            raise Exception("Wi-Fi 未連線")

        response = urequests.post(
            API_URL,
            data=ujson.dumps({"uid": uid}),
            headers={
                "Content-Type": "application/json"
            }
        )

        if response.status_code != 200:
            raise Exception(
                "HTTP Error: " + str(response.status_code)
            )

        result = response.json()

        print("使用者:", result.get("name"))
        print("驗證結果:", result.get("result"))
        print("驗證原因:", result.get("reason"))

        if result.get("result") == "allowed":

            led.off()
            print("允許通行")

        else:

            led.on()
            print("拒絕通行")

        print("門禁紀錄已儲存至資料庫")

    except Exception as e:

        led.on()
        print("API 連線失敗:", e)
        print("拒絕通行")

    finally:

        if response is not None:
            response.close()

# =========================
# RFID 門禁主程式
# =========================

print("========================")
print("智慧門禁系統啟動")
print("API:", API_URL)
print("等待卡片感應...")

last_uid = None
last_time = time.ticks_ms()

while True:

    stat, tag_type = rfid.request(rfid.REQIDL)

    if stat == rfid.OK:

        stat, raw_uid = rfid.anticoll()

        if stat == rfid.OK:

            uid = " ".join(
                "{:02X}".format(x)
                for x in raw_uid[:4]
            )

            now = time.ticks_ms()

            # 避免短時間重複寫入
            if uid != last_uid or \
               time.ticks_diff(now, last_time) > 3000:

                last_uid = uid
                last_time = now

                print("------------------------")
                print("卡片 UID:", uid)

                verify_card(uid)

                time.sleep(2)
                led.off()

                print("等待下一張卡片...")

    time.sleep_ms(100)
