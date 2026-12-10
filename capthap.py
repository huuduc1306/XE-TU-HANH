from machine import Pin, PWM, I2C, time_pulse_us
import network
import socket
import time

# ================= 1. HẰNG SỐ PHẦN CỨNG & MẠNG =================
WIFI_SSID = "Xe_Robot_ESP32"
WIFI_PASS = "12345678"

SERVO_PIN = 11
GOC_NHIN_THANG = 90
GOC_NHIN_PHAI  = 165
GOC_NHIN_TRAI  = 30

TRIG_PIN = 9
ECHO_PIN = 10
KHOANG_CACH_MAX = 200

TOC_DO_THANG = 25000
TOC_DO_RE    = 41000

LCD_SDA  = 5
LCD_SCL  = 4
LCD_ADDR = 0x27

# ================= 2. KHỞI TẠO NGOẠI VI (Ô 1 - 4) =================
# Servo SG90 (Ô 2)
servo = PWM(Pin(SERVO_PIN), freq=50)

# Cảm biến siêu âm HC-SR04 (Ô 1)
trig = Pin(TRIG_PIN, Pin.OUT)
echo = Pin(ECHO_PIN, Pin.IN)

# Mạch cầu H L298N (Ô 3)
IN1 = Pin(36, Pin.OUT)
IN2 = Pin(37, Pin.OUT)
IN3 = Pin(38, Pin.OUT)
IN4 = Pin(41, Pin.OUT)
ENA = PWM(Pin(35), freq=1000)
ENB = PWM(Pin(42), freq=1000)

# Lớp điều khiển LCD 16x2 I2C (Ô 4)
class LCD:
    def __init__(self, i2c, addr=0x27):
        self.i2c = i2c
        self.addr = addr
        self.bl = 0x08
        time.sleep_ms(50)
        for d in (0x30, 0x30, 0x30, 0x20):
            self._w4(d)
            time.sleep_ms(5)
        self._cmd(0x28)
        self._cmd(0x0C)
        self._cmd(0x06)
        self.clear()

    def _w4(self, d):
        self.i2c.writeto(self.addr, bytes([d | self.bl | 0x04]))
        time.sleep_us(2)
        self.i2c.writeto(self.addr, bytes([d | self.bl]))
        time.sleep_us(50)

    def _send(self, v, rs):
        self._w4((v & 0xF0) | rs)
        self._w4(((v << 4) & 0xF0) | rs)

    def _cmd(self, c):
        self._send(c, 0)

    def clear(self):
        self._cmd(0x01)
        time.sleep_ms(2)

    def show(self, line1="", line2=""):
        for row, text in enumerate((line1, line2)):
            self._cmd(0x80 | (0x40 * row))
            for ch in "{:<16}".format(text)[:16]:
                self._send(ord(ch), 1)

try:
    i2c = I2C(0, sda=Pin(LCD_SDA), scl=Pin(LCD_SCL), freq=100000)
    lcd = LCD(i2c, LCD_ADDR)
except Exception as e:
    print("Loi LCD:", e)
    lcd = None

# ================= 3. CÁC HÀM TRUYỀN THÔNG & CHẤP HÀNH =================
# Ô 8: Gửi dữ liệu hiển thị ra LCD
def lcd_show(l1, l2=""):
    if lcd:
        try:
            lcd.show(l1, l2)
        except Exception:
            pass

# Ô 7: Xuất PWM và logic điều khiển 4 động cơ qua L298N
def stop_car():
    ENA.duty_u16(0)
    ENB.duty_u16(0)
    IN1.value(0)
    IN2.value(0)
    IN3.value(0)
    IN4.value(0)

def forward():
    ENA.duty_u16(TOC_DO_THANG)
    ENB.duty_u16(TOC_DO_THANG)
    IN1.value(0)
    IN2.value(1)
    IN3.value(1)
    IN4.value(0)

def backward():
    ENA.duty_u16(TOC_DO_THANG)
    ENB.duty_u16(TOC_DO_THANG)
    IN1.value(1)
    IN2.value(0)
    IN3.value(0)
    IN4.value(1)

def turn_left():
    ENA.duty_u16(TOC_DO_RE)
    ENB.duty_u16(TOC_DO_RE)
    IN1.value(1)
    IN2.value(0)
    IN3.value(1)
    IN4.value(0)

def turn_right():
    ENA.duty_u16(TOC_DO_RE)
    ENB.duty_u16(TOC_DO_RE)
    IN1.value(0)
    IN2.value(1)
    IN3.value(0)
    IN4.value(1)

# Ô 6: Điều khiển góc quay Servo SG90
def set_angle(goc):
    duty = int(1638 + (goc / 180.0) * (8192 - 1638))
    servo.duty_u16(duty)

# Ô 5: Đo khoảng cách từ cảm biến siêu âm HC-SR04
def get_distance():
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)
    try:
        us = time_pulse_us(echo, 1, 25000)
        if us > 0:
            kc = (us * 0.034) / 2
            if 2.0 <= kc <= 400.0:
                return kc
    except Exception:
        pass
    return KHOANG_CACH_MAX

# Ô 14 & Ô 15: Khởi tạo kết nối Wi-Fi AP và Socket Server không chặn
def init_network():
    ap = network.WLAN(network.AP_IF)
    ap.active(True)
    ap.config(essid=WIFI_SSID, password=WIFI_PASS, authmode=network.AUTH_WPA_WPA2_PSK)
    while not ap.active():
        time.sleep(0.1)
    ip = ap.ifconfig()[0]
    print("Đã phát Wi-Fi:", WIFI_SSID, "| IP:", ip)

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', 80))
    server.listen(5)
    server.setblocking(False)
    return server, ip