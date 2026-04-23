import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Twist
from cv_bridge import CvBridge
from rclpy.qos import qos_profile_sensor_data
import cv2
import numpy as np
import math

class RotaFullStack(Node):
    def __init__(self):
        super().__init__('rota_full_stack')
        # Abonelikler (Kamera ve Odometri)
        self.subscription_img = self.create_subscription(Image, '/rota_camera/image_raw', self.image_callback, qos_profile=qos_profile_sensor_data)
        self.subscription_odom = self.create_subscription(Odometry, '/odom', self.odom_callback, 10)
        
        self.publisher = self.create_publisher(Twist, '/cmd_vel', 10)
        self.bridge = CvBridge()
        
        # Telemetri ve Hafiza
        self.pos_x, self.pos_y, self.yaw, self.speed = 0.0, 0.0, 0.0, 0.0
        self.last_error = 0
        self.blind_counter = 0
        self.detected_sign = "YOK"
        
        self.get_logger().info('V10 Full Stack Kokpit Hazir! Marmara Robotaksi Gazliyor! 🚀')

    def odom_callback(self, msg):
        self.pos_x = msg.pose.pose.position.x
        self.pos_y = msg.pose.pose.position.y
        self.speed = msg.twist.twist.linear.x
        q = msg.pose.pose.orientation
        self.yaw = math.degrees(math.atan2(2*(q.w*q.z + q.x*q.y), 1-2*(q.y*q.y + q.z*q.z)))

    def detect_signs(self, frame):
        # Kirmizi Tabelalari Bul (V9 Mantigi)
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        lower_red1, upper_red1 = np.array([0, 100, 100]), np.array([10, 255, 255])
        lower_red2, upper_red2 = np.array([160, 100, 100]), np.array([179, 255, 255])
        red_mask = cv2.inRange(hsv, lower_red1, upper_red1) + cv2.inRange(hsv, lower_red2, upper_red2)
        
        contours, _ = cv2.findContours(red_mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        self.detected_sign = "SERBEST"
        
        for cnt in contours:
            if cv2.contourArea(cnt) > 500:
                x, y, w, h = cv2.boundingRect(cnt)
                if 0.7 < w/h < 1.3: # Tabela geometrisi
                        cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 0, 255), 3)
                        sign_gray = cv2.cvtColor(frame[y:y+h, x:x+w], cv2.COLOR_BGR2GRAY)
                        _, sign_thresh = cv2.threshold(sign_gray, 60, 255, cv2.THRESH_BINARY_INV)
                        
                        # Ekranı sol ve sağ olarak ikiye bölüp yoğunlukları topluyoruz
                        left_sum = np.sum(sign_thresh[:, :w//2])
                        right_sum = np.sum(sign_thresh[:, w//2:])
                        
                        # Sağ ve sol arasındaki farkı hesaplıyoruz
                        fark = abs(left_sum - right_sum)
                        toplam = left_sum + right_sum
                        
                        # Eğer iki taraf birbirine çok yakınsa (fark %15'ten küçükse) tabela simetriktir
                        if fark < (toplam * 0.30):
                            self.detected_sign = "GIRILMEZ"
                        elif left_sum < right_sum:
                            self.detected_sign = "SOLA DONUS YASAK"
                        else:
                            self.detected_sign = "SAGA DONUS YASAK"

    def image_callback(self, data):
        try:
            raw_frame = self.bridge.imgmsg_to_cv2(data, 'bgr8')
            h, w = raw_frame.shape[:2]

            # 1. TABELA ANALIZI (Raw Frame uzerinde)
            self.detect_signs(raw_frame)

            # 2. SERIT ANALIZI (Warped Frame uzerinde)
            src = np.float32([[w*0.05, h*0.55], [w*0.95, h*0.55], [0, h], [w, h]])
            dst = np.float32([[0, 0], [w, 0], [0, h], [w, h]])
            matrix = cv2.getPerspectiveTransform(src, dst)
            warped = cv2.warpPerspective(raw_frame, matrix, (w, h))
            
            gray = cv2.cvtColor(warped, cv2.COLOR_BGR2GRAY)
            _, thresh = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY)
            roi = thresh[int(h*0.3):int(h*0.85), :] # Kalin cizgi filtresi
            M = cv2.moments(roi)

            msg = Twist()
            status, color = "OTONOM", (0, 255, 0)

            if M['m00'] > 1000:
                cx = int(M['m10']/M['m00'])
                error = cx - w/2
                self.last_error, self.blind_counter = error, 0
                
                # Dinamik Manevra (Eksiler silindi, araç İLERİ gidecek)
                msg.linear.x = 1.2 if abs(error) > 60 else 2.2
                
                # Direksiyon Yönü Düzeltildi (Başına EKSİ eklendi)
                # Çünkü ROS'ta sağa dönmek için açı negatif olmalıdır.
                msg.angular.z = -float(error) / (40 if abs(error) > 60 else 100)
            else:
                self.blind_counter += 1
                if self.blind_counter < 60: # Kör Sürüş
                    # Hız ileri (+0.8), Direksiyon yönü düzeltildi (EKSİ eklendi)
                    msg.linear.x, msg.angular.z = 0.8, -float(self.last_error) / 120
                    status, color = "KOR SURUS", (0, 255, 255)
                else:
                    msg.linear.x, msg.angular.z, status, color = 0.0, 0.0, "DURDU", (0, 0, 255)

            self.publisher.publish(msg)

            # 3. PRO TELEMETRI SIDEBAR
            sidebar = np.zeros((h, 300, 3), dtype=np.uint8)
            data_list = [
                ("ROTA TELEMETRI", (255, 255, 255), 1.0),
                (f"DURUM: {status}", color, 0.8),
                (f"TABELA: {self.detected_sign}", (100, 100, 255), 0.7),
                (f"X: {self.pos_x:.2f}", (200, 200, 200), 0.7),
                (f"SPD: {abs(self.speed):.2f} m/s", (0, 255, 255), 0.7),
                (f"YAW: {self.yaw:.1f}", (0, 255, 0), 0.7),
                (f"SAPMA: {int(self.last_error)}px", (255, 255, 0), 0.7)
            ]
            for i, (txt, clr, sz) in enumerate(data_list):
                cv2.putText(sidebar, txt, (15, 50 + i*40), cv2.FONT_HERSHEY_SIMPLEX, sz, clr, 2)

            # Ekrani Birlestir
            top_row = np.hstack((raw_frame, sidebar))
            bottom_row = cv2.resize(np.hstack((warped, cv2.cvtColor(thresh, cv2.COLOR_GRAY2BGR))), (top_row.shape[1], int(h/3)))
            final = np.vstack((top_row, bottom_row))

            cv2.imshow("MARMARA ROTA - MISSION CONTROL", cv2.resize(final, (int(final.shape[1]*0.7), int(final.shape[0]*0.7))))
            cv2.waitKey(1)
            
        except Exception as e:
            print(f"Hata: {e}")

def main():
    rclpy.init()
    rclpy.spin(RotaFullStack())
    rclpy.shutdown()

if __name__ == '__main__':
    main()
