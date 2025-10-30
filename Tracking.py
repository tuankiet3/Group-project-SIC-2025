import cv2
import pickle
import numpy as np
import os
import cvzone

# --- CÁC THAM SỐ CẤU HÌNH ---
VIDEO_SOURCE = 'carPark.mp4'
IMAGE_SOURCE = 'carParkImg.png'
POSITIONS_FILE = 'CarParkPolygons'


# --- LỚP HỌC NÚT BẤM (BUTTON CLASS) ---
class Button:
    """Lớp để tạo và quản lý các nút bấm có thể nhấp chuột trên màn hình."""

    def __init__(self, pos, width, height, text, font_scale=1.5, thickness=2):
        self.pos = pos
        self.width = width
        self.height = height
        self.text = text
        self.font_scale = font_scale
        self.thickness = thickness

    def draw(self, img):
        """Vẽ nút bấm lên ảnh."""
        cv2.rectangle(img, self.pos, (self.pos[0] + self.width, self.pos[1] + self.height), (225, 225, 225), -1)
        cv2.rectangle(img, self.pos, (self.pos[0] + self.width, self.pos[1] + self.height), (50, 50, 50),
                      self.thickness)

        text_size = cv2.getTextSize(self.text, cv2.FONT_HERSHEY_PLAIN, self.font_scale, self.thickness)[0]
        text_x = self.pos[0] + (self.width - text_size[0]) // 2
        text_y = self.pos[1] + (self.height + text_size[1]) // 2

        cv2.putText(img, self.text, (text_x, text_y), cv2.FONT_HERSHEY_PLAIN, self.font_scale, (0, 0, 0),
                    self.thickness)

    def is_clicked(self, x, y):
        """Kiểm tra xem tọa độ (x, y) có nằm trong nút không."""
        return self.pos[0] < x < self.pos[0] + self.width and \
            self.pos[1] < y < self.pos[1] + self.height


# --- CÁC HÀM CHỨC NĂNG ---
def load_positions():
    if os.path.exists(POSITIONS_FILE):
        with open(POSITIONS_FILE, 'rb') as f:
            return pickle.load(f)
    return []


def save_positions(polygons):
    with open(POSITIONS_FILE, 'wb') as f:
        pickle.dump(polygons, f)
    print("Đã lưu các vị trí!")


def run_space_picker():
    """Chế độ chỉnh sửa/tạo các vùng đỗ xe."""
    polygons = load_positions()
    current_polygon = []

    try:
        img = cv2.imread(IMAGE_SOURCE)
        if img is None: raise FileNotFoundError
    except FileNotFoundError:
        print(f"Lỗi: Không tìm thấy file ảnh '{IMAGE_SOURCE}'.")
        return 'quit'

    # **THAY ĐỔI**: Loại bỏ nút "Start Video"
    button_list = [
        Button((10, 10), 200, 50, "Save & Start"),
        Button((220, 10), 170, 50, "Remove Last"),
        Button((400, 10), 150, 50, "Clear All")
    ]
    window_name = "Space Picker"
    cv2.namedWindow(window_name)

    def mouse_handler(event, x, y, flags, params):
        nonlocal current_polygon
        if event == cv2.EVENT_LBUTTONDOWN:
            action_taken = False
            for button in button_list:
                if button.is_clicked(x, y):
                    # **THAY ĐỔI**: Logic của nút "Save"
                    if button.text == "Save & Start":
                        # Chỉ lưu và chuyển khi có ít nhất một vùng được vẽ
                        if polygons:
                            save_positions(polygons)
                            params['action'] = 'start_video'  # Đặt hành động để thoát vòng lặp
                        else:
                            print("Vui lòng vẽ ít nhất một vị trí trước khi lưu.")
                    elif button.text == "Remove Last":
                        if polygons: polygons.pop()
                    elif button.text == "Clear All":
                        polygons.clear()
                    action_taken = True
                    break
            if action_taken: return

            current_polygon.append((x, y))
            if len(current_polygon) == 4:
                polygons.append(list(current_polygon))
                current_polygon.clear()

        elif event == cv2.EVENT_RBUTTONDOWN:
            for i, poly in enumerate(polygons):
                if cv2.pointPolygonTest(np.array(poly, np.int32), (x, y), False) >= 0:
                    polygons.pop(i)
                    break

    mouse_params = {'action': None}
    cv2.setMouseCallback(window_name, mouse_handler, mouse_params)

    while True:
        display_img = img.copy()
        for poly in polygons: cv2.polylines(display_img, [np.array(poly, np.int32)], True, (255, 0, 255), 2)
        if current_polygon:
            for point in current_polygon: cv2.circle(display_img, point, 5, (0, 255, 0), -1)
            for i in range(len(current_polygon) - 1): cv2.line(display_img, current_polygon[i], current_polygon[i + 1],
                                                               (0, 255, 0), 2)

        for button in button_list: button.draw(display_img)

        cv2.imshow(window_name, display_img)

        if cv2.waitKey(1) & 0xFF == ord('q') or mouse_params['action'] == 'start_video':
            break

    cv2.destroyAllWindows()
    return 'video' if load_positions() else 'quit'


def run_video_processor():
    """Chế độ phát hiện xe trong video."""
    cap = cv2.VideoCapture(VIDEO_SOURCE)
    if not cap.isOpened():
        print(f"Lỗi: Không thể mở file video '{VIDEO_SOURCE}'.")
        return 'picker'

    polygons = load_positions()
    button_list = [
        Button((10, 10), 160, 40, "Edit Spaces"),
        Button((180, 10), 120, 40, "Quit")
    ]
    window_name = "Parking Cam"
    cv2.namedWindow(window_name)

    def mouse_handler(event, x, y, flags, params):
        if event == cv2.EVENT_LBUTTONDOWN:
            for button in button_list:
                if button.is_clicked(x, y):
                    if button.text == "Edit Spaces":
                        params['action'] = 'picker'
                    elif button.text == "Quit":
                        params['action'] = 'quit'
                    break

    mouse_params = {'action': None}
    cv2.setMouseCallback(window_name, mouse_handler, mouse_params)

    while True:
        if cap.get(cv2.CAP_PROP_POS_FRAMES) == cap.get(cv2.CAP_PROP_FRAME_COUNT):
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        success, img = cap.read()
        if not success: break

        img_gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        img_blur = cv2.GaussianBlur(img_gray, (3, 3), 1)
        img_threshold = cv2.adaptiveThreshold(img_blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                              cv2.THRESH_BINARY_INV, 25, 16)
        img_median = cv2.medianBlur(img_threshold, 5)
        img_dilate = cv2.dilate(img_median, np.ones((3, 3), np.uint8), iterations=1)

        space_counter = 0
        for poly in polygons:
            pts = np.array(poly, np.int32)
            color = (0, 255, 0)
            mask = np.zeros(img_dilate.shape[:2], dtype=np.uint8)
            cv2.fillPoly(mask, [pts], 255)
            count = cv2.countNonZero(cv2.bitwise_and(img_dilate, img_dilate, mask=mask))
            if count > 500:
                color = (0, 0, 255)
            else:
                space_counter += 1
            cv2.polylines(img, [pts], True, color, 2)

        for button in button_list: button.draw(img)
        cvzone.putTextRect(img, f'Free: {space_counter}/{len(polygons)}', (10, 100), scale=2,
                           thickness=2, offset=10, colorR=(0, 200, 0))

        cv2.imshow(window_name, img)

        action = mouse_params['action']
        key = cv2.waitKey(10) & 0xFF
        if key == ord('q') or action == 'picker' or action == 'quit':
            return action if action else 'quit'

    cap.release()
    cv2.destroyAllWindows()
    return 'quit'


def main():
    if not os.path.exists(IMAGE_SOURCE):
        print(f"Lỗi nghiêm trọng: File ảnh nền '{IMAGE_SOURCE}' không tồn tại. Không thể chạy.")
        return

    mode = 'picker' if not load_positions() else 'video'

    while True:
        if mode == 'picker':
            next_mode = run_space_picker()
            mode = 'video' if next_mode != 'quit' else 'quit'
        elif mode == 'video':
            next_mode = run_video_processor()
            mode = 'picker' if next_mode == 'picker' else 'quit'
        elif mode == 'quit':
            break

    print("Đã thoát chương trình.")
    cv2.destroyAllWindows()


if __name__ == '__main__':
    main()