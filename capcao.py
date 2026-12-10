import time
from capthap import (
    GOC_NHIN_THANG, GOC_NHIN_PHAI, GOC_NHIN_TRAI,
    lcd_show, stop_car, forward, backward, turn_left, turn_right,
    set_angle, get_distance, init_network
)

# ================= 1. THÔNG SỐ THUẬT TOÁN CẤP CAO =================
NGUONG_VAT_CAN = 25     # cm
NGUONG_KET     = 30     # cm
THOI_GIAN_LUI  = 0.35   # giây
THOI_GIAN_RE   = 0.55   # giây

# ================= 2. GIAO DIỆN WEB ĐIỀU KHIỂN (Ô 17) =================
HTML_PAGE = """<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">
<title>Dieu Khien Xe Robot</title>
<style>
  body { font-family: Arial, sans-serif; text-align: center; background: #121212; color: #fff; margin: 0; padding: 15px; user-select: none; }
  h2 { margin-top: 5px; color: #00e676; }
  .mode-box { margin: 15px 0; display: flex; justify-content: center; gap: 10px; }
  .mode-btn { padding: 12px 20px; font-size: 16px; font-weight: bold; border: none; border-radius: 8px; cursor: pointer; background: #333; color: #aaa; }
  .active-manual { background: #2979ff !important; color: #fff !important; }
  .active-auto { background: #00c853 !important; color: #fff !important; }
  .grid { display: grid; grid-template-columns: repeat(3, 95px); grid-gap: 12px; justify-content: center; margin-top: 25px; }
  .btn { width: 95px; height: 95px; font-size: 20px; font-weight: bold; border: none; border-radius: 18px; background: #2c2c2c; color: white; box-shadow: 0 5px #000; touch-action: manipulation; }
  .btn:active { background: #00e676; color: #000; transform: translateY(4px); box-shadow: 0 1px #000; }
  .stop-btn { background: #d50000; }
  .stop-btn:active { background: #ff5252; }
  #status { margin-top: 20px; font-size: 16px; color: #ffd600; }
</style>
</head>
<body>
  <h2>ESP32 ROBOT CAR</h2>
  <div class="mode-box">
    <button id="btnManual" class="mode-btn active-manual" onclick="setMode('manual')">THỦ CÔNG</button>
    <button id="btnAuto" class="mode-btn" onclick="setMode('auto')">TỰ ĐỘNG</button>
  </div>
  <div id="status">Chế độ: Điều khiển tay</div>

  <div class="grid" id="pad">
    <div></div>
    <button class="btn" ontouchstart="cmd('F')" ontouchend="cmd('S')" onmousedown="cmd('F')" onmouseup="cmd('S')">TIẾN</button>
    <div></div>
    <button class="btn" ontouchstart="cmd('L')" ontouchend="cmd('S')" onmousedown="cmd('L')" onmouseup="cmd('S')">TRÁI</button>
    <button class="btn stop-btn" onclick="cmd('S')">DỪNG</button>
    <button class="btn" ontouchstart="cmd('R')" ontouchend="cmd('S')" onmousedown="cmd('R')" onmouseup="cmd('S')">PHẢI</button>
    <div></div>
    <button class="btn" ontouchstart="cmd('B')" ontouchend="cmd('S')" onmousedown="cmd('B')" onmouseup="cmd('S')">LÙI</button>
    <div></div>
  </div>

<script>
  function cmd(c) {
    fetch('/cmd?c=' + c).catch(e => {});
  }
  function setMode(m) {
    fetch('/mode?m=' + m).then(() => {
      if (m === 'auto') {
        document.getElementById('btnAuto').classList.add('active-auto');
        document.getElementById('btnManual').classList.remove('active-manual');
        document.getElementById('status').innerText = 'Chế độ: Tự động tránh vật cản';
      } else {
        document.getElementById('btnManual').classList.add('active-manual');
        document.getElementById('btnAuto').classList.remove('active-auto');
        document.getElementById('status').innerText = 'Chế độ: Điều khiển tay';
      }
    });
  }
</script>
</body>
</html>
"""

# ================= 3. HÀM QUÉT KHÔNG GIAN HAI BÊN (Ô 11) =================
def look_right():
    set_angle(GOC_NHIN_PHAI)
    time.sleep(0.4)
    d = get_distance()
    set_angle(GOC_NHIN_THANG)
    time.sleep(0.2)
    return d

def look_left():
    set_angle(GOC_NHIN_TRAI)
    time.sleep(0.4)
    d = get_distance()
    set_angle(GOC_NHIN_THANG)
    time.sleep(0.2)
    return d

# ================= 4. XỬ LÝ YÊU CẦU WEB & CHUYỂN CHẾ ĐỘ (Ô 16 - 20) =================
mode = "MANUAL"

def check_web_requests(server):
    global mode
    try:
        conn, addr = server.accept()
        conn.settimeout(0.2)
        req = conn.recv(1024).decode('utf-8')
        
        if "GET /cmd?c=F" in req:
            mode = "MANUAL"
            forward()
            lcd_show("Tay: DI THANG", "")
            conn.send("HTTP/1.1 200 OK\r\n\r\nOK")
        elif "GET /cmd?c=B" in req:
            mode = "MANUAL"
            backward()
            lcd_show("Tay: LUI XE", "")
            conn.send("HTTP/1.1 200 OK\r\n\r\nOK")
        elif "GET /cmd?c=L" in req:
            mode = "MANUAL"
            turn_left()
            lcd_show("Tay: RE TRAI", "")
            conn.send("HTTP/1.1 200 OK\r\n\r\nOK")
        elif "GET /cmd?c=R" in req:
            mode = "MANUAL"
            turn_right()
            lcd_show("Tay: RE PHAI", "")
            conn.send("HTTP/1.1 200 OK\r\n\r\nOK")
        elif "GET /cmd?c=S" in req:
            mode = "MANUAL"
            stop_car()
            lcd_show("Tay: DUNG XE", "")
            conn.send("HTTP/1.1 200 OK\r\n\r\nOK")
        elif "GET /mode?m=auto" in req:
            mode = "AUTO"
            set_angle(GOC_NHIN_THANG)
            lcd_show("Che do: TU DONG", "Dang quet...")
            conn.send("HTTP/1.1 200 OK\r\n\r\nOK")
        elif "GET /mode?m=manual" in req:
            mode = "MANUAL"
            stop_car()
            lcd_show("Che do: THU CONG", "San sang lai")
            conn.send("HTTP/1.1 200 OK\r\n\r\nOK")
        else:
            conn.send("HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nConnection: close\r\n\r\n")
            conn.sendall(HTML_PAGE.encode('utf-8'))
        conn.close()
    except OSError:
        pass
    except Exception:
        pass

# ================= 5. THUẬT TOÁN TRÁNH VẬT CẢN TỰ ĐỘNG (Ô 9 - 13) =================
def avoid_obstacle(server, last_lcd):
    front_dist = get_distance()  # Ô 9

    if front_dist > NGUONG_VAT_CAN:
        forward()
        if time.ticks_diff(time.ticks_ms(), last_lcd) > 400:
            lcd_show("Auto: Di thang", "Truoc: {:.0f} cm".format(front_dist))
            last_lcd = time.ticks_ms()
        time.sleep(0.03)
        return last_lcd

    # Phát hiện vật cản <= 25 cm: Dừng & lùi ngắn (Ô 10)
    lcd_show("Co vat can!", "Truoc: {:.0f} cm".format(front_dist))
    stop_car()
    time.sleep(0.1)

    check_web_requests(server)
    if mode != "AUTO":
        return last_lcd

    backward()
    time.sleep(THOI_GIAN_LUI)
    stop_car()
    time.sleep(0.1)

    # Quét hai bên (Ô 11)
    lcd_show("Dang quet...", "")
    right_dist = look_right()
    left_dist  = look_left()
    lcd_show("P:{:.0f}cm T:{:.0f}cm".format(right_dist, left_dist), "Dang quyet dinh")
    time.sleep(0.1)

    check_web_requests(server)
    if mode != "AUTO":
        return last_lcd

    # Xử lý tình huống bị kẹt (Ô 12) hoặc chọn hướng rẽ tối ưu (Ô 13)
    if right_dist <= NGUONG_KET and left_dist <= NGUONG_KET:
        lcd_show("BI KET!", "Quay dau 180")
        backward()
        time.sleep(THOI_GIAN_LUI * 1.5)
        stop_car()
        time.sleep(0.1)
        turn_right()
        time.sleep(THOI_GIAN_RE * 2.2)
    elif right_dist > left_dist:
        lcd_show("Re PHAI >>>", "P:{:.0f} > T:{:.0f}".format(right_dist, left_dist))
        turn_right()
        time.sleep(THOI_GIAN_RE)
    else:
        lcd_show("<<< Re TRAI", "T:{:.0f} >= P:{:.0f}".format(left_dist, right_dist))
        turn_left()
        time.sleep(THOI_GIAN_RE)

    stop_car()
    time.sleep(0.1)
    return last_lcd

# ================= 6. VÒNG LẶP CHÍNH =================
def main():
    server, ip = init_network()
    stop_car()
    set_angle(GOC_NHIN_THANG)
    time.sleep(0.5)

    last_lcd = 0
    lcd_show("Che do: THU CONG", "IP: " + ip)
    print("Hệ thống sẵn sàng! Kết nối Wi-Fi và truy cập", ip)

    while True:
        check_web_requests(server)
        if mode == "AUTO":
            last_lcd = avoid_obstacle(server, last_lcd)
        else:
            time.sleep(0.01)

if __name__ == "__main__":
    main()