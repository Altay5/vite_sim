#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
import os

class RotaDataCollector(Node):
    def __init__(self):
        super().__init__('rota_data_collector')
        
        # Kamera verisine abone oluyoruz
        self.subscription = self.create_subscription(
            Image, 
            '/rota_camera/image_raw', 
            self.image_callback, 
            10
        )
        self.bridge = CvBridge()
        
        # Görüntülerin kaydedileceği klasör
        self.save_dir = os.path.expanduser('~/rota_ws/dataset/images/')
        if not os.path.exists(self.save_dir):
            os.makedirs(self.save_dir)
            self.get_logger().info(f"Klasör oluşturuldu: {self.save_dir}")

        self.image_counter = 0
        self.frame_skip = 10  # 30 FPS'de her 10 karede 1 fotoğraf kaydeder (Saniyede 3 fotoğraf)
        self.current_frame = 0
        
        self.get_logger().info('📸 Veri Toplama Modülü Aktif! YOLOv8 için fotoğraflar çekiliyor...')

    def image_callback(self, data):
        try:
            # Gelen ROS Image mesajını OpenCV formatına çeviriyoruz
            cv_image = self.bridge.imgmsg_to_cv2(data, 'bgr8')
            
            # Her N karede bir fotoğraf kaydet
            self.current_frame += 1
            if self.current_frame % self.frame_skip == 0:
                filename = os.path.join(self.save_dir, f"rota_sign_{self.image_counter:05d}.jpg")
                cv2.imwrite(filename, cv_image)
                
                # Terminalde bilgi ver (Her 50 fotoğrafta bir)
                if self.image_counter % 50 == 0:
                    self.get_logger().info(f"💾 Kaydedilen fotoğraf sayısı: {self.image_counter} -> {filename}")
                
                self.image_counter += 1
                
            # İsteğe bağlı: Neler çekildiğini küçük bir pencerede göster
            cv_resized = cv2.resize(cv_image, (400, 300))
            cv2.imshow("Data Collection - Rota Camera", cv_resized)
            cv2.waitKey(1)
            
        except Exception as e:
            self.get_logger().error(f"Hata oluştu: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = RotaDataCollector()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info('Kayıt durduruldu. Veri toplama tamamlandı.')
    finally:
        node.destroy_node()
        rclpy.shutdown()
        cv2.destroyAllWindows()

if __name__ == '__main__':
    main()
