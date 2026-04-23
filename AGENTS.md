# PROJE DURUM RAPORU VE YAPAY ZEKA HAFIZASI (ROBOTAXI) - V2

## 1. Proje Amacı
ROS 2 (Humble) ve Gazebo Classic kullanarak Marmara Üniversitesi Teknofest Robotaxi yarışması için otonom bir simülasyon geliştiriyoruz. Araç bir pistte OpenCV ile şerit takibi yapacak ve YOLO (Derin Öğrenme) ile trafik tabelalarını tanıyacak.

## 2. Mevcut Mimari ve Fiziksel Durum
Araç otonom şerit takibi yapabiliyor ve melez/tank fiziğinden kurtarılıp tamamen **Gerçek Otomobil Fiziğine (Ackermann Steering)** geçirildi.
* **Şasi ve Güç:** Araç Arkadan İtişli (RWD) olarak ayarlandı. Eklentiye `max_wheel_torque` (200.0) ve mafsallara `limit effort` (10000.0) değerleri verilerek Gazebo'nun fiziksel güç kilitlenmesi çözüldü.
* **Direksiyon (Ön Tekerler):** Ön tekerleklere `revolute` mafsallarla direksiyon taşıyıcıları (steering links) eklendi. Motor gücü buradan alındı.
* **Beyin (Eklenti):** ROS 2 uyumlu `libgazebo_ros_ackermann_drive.so` eklentisi kullanılıyor. Sistemin çökmesini engelleyen "hayalet direksiyon" (steering_wheel_link) başarıyla entegre edildi.
* **Otonom Sürüş (line_follower.py):** Kamera Kuş Bakışı (Bird's Eye View) perspektifiyle şeritleri filtreliyor. Hız ve sapma hataları (ters yön) düzeltildi, araç şerit üzerinde stabil kalabiliyor.

## 3. Önemli Frekanslar (Topics)
* **Motor Kontrolü:** `/cmd_vel` (geometry_msgs/Twist)
* **Kamera Yayını:** `/rota_camera/image_raw` (sensor_msgs/Image)
* **Odometri (Konum):** `/odom` (nav_msgs/Odometry)

## 4. Önemli Dosyalar
* **XACRO (Fizik ve Kasa):** `~/rota_ws/src/rota_marmara_sim/urdf/rota_car.xacro` (Tam Ackermann uyumlu)
* **Başlatma (Launch):** `~/rota_ws/src/rota_marmara_sim/launch/sim.launch.py`
* **Otonom Sürüş Kodu:** `~/rota_ws/src/rota_marmara_sim/scripts/line_follower.py`

## 5. Sıradaki Hedef (Buradan Devam Et)
* OpenCV renk eşikleme ile tabela tanıma mantığının yetersiz olduğu görüldü (Girilmez tabelasındaki simetri sorunu vb.).
* **Yeni Hedef:** Aracın kamerasıyla Gazebo içindeki tabelalardan otomatik olarak binlerce fotoğraf çekecek bir veri seti (dataset) toplama kodu yazılacak. Bu fotoğraflarla YOLOv8 (Yapay Zeka) modeli eğitilecek.
