Dưới đây là mẫu README.md được thiết kế chuyên nghiệp, rõ ràng và làm nổi bật các tính năng kỹ thuật cốt lõi của dự án.

# 🍜 ĂN CHI ĐÂY? 

**Ăn Chi Đây?** là một ứng dụng web thông minh giúp giải quyết câu hỏi muôn thuở: "Hôm nay ăn gì?". 
Dự án ứng dụng **Hệ chuyên gia Logic mờ (Fuzzy Logic)** kết hợp với dữ liệu thời tiết theo thời gian thực và thuật toán tìm đường để đưa ra các đề xuất quán ăn phù hợp nhất với hoàn cảnh cá nhân của người dùng.

## ✨ Tính năng nổi bật

* **🧠 Đề xuất bằng Fuzzy Logic:** Đánh giá mức độ phù hợp của các loại bữa ăn (Snack, Fast food, Full meal, Healthy) và nền ẩm thực (Việt, Nhật, Hàn, Âu, Đồ uống, Tráng miệng) dựa trên 5 biến đầu vào:
    * Ngân sách
    * Mức độ đói
    * Thời tiết (Tích hợp API Open-Meteo)
    * Thời gian rảnh
    * Mục tiêu sức khoẻ
* **🗺️ Tích hợp Bản đồ & Định vị:** * Tự động lấy toạ độ GPS của người dùng hoặc tìm kiếm địa chỉ thủ công qua LocationIQ API.
    * Hiển thị trực quan vị trí và các quán ăn đề xuất trên bản đồ tương tác (Folium).
* **🛣️ Tính toán khoảng cách thực tế (Smart Routing):** Không chỉ dùng khoảng cách đường chim bay (Haversine), ứng dụng sử dụng dữ liệu mạng lưới giao thông từ Overpass API và áp dụng **thuật toán Dijkstra** để tính toán khoảng cách di chuyển thực tế.
* **👤 Quản lý cá nhân hóa:** Lưu trữ lịch sử tìm kiếm và danh sách quán ăn yêu thích.

## 🛠️ Công nghệ sử dụng

* **Ngôn ngữ & Framework:** Python, Streamlit
* **Toán học & Giải thuật:** `scikit-fuzzy` (Logic mờ), Thuật toán Dijkstra, Haversine
* **Bản đồ & Không gian:** `folium`, `geopy`, `streamlit-folium`
* **External APIs:**
    * [LocationIQ](https://locationiq.com/) (Geocoding & Autocomplete)
    * [Geoapify](https://www.geoapify.com/) (Tìm kiếm địa điểm/Nhà hàng)
    * [Open-Meteo](https://open-meteo.com/) (Dữ liệu thời tiết)
    * [Overpass API](https://overpass-api.de/) (Truy xuất mạng lưới đường đi OpenStreetMap)

## 📁 Cấu trúc dự án
```
├── main.py              # Giao diện chính (Streamlit UI), xử lý logic frontend và quản lý trạng thái.
├── fuzzy_logic.py       # Chứa hệ luật suy diễn mờ (Fuzzy Rules), hàm thành viên và gọi API (Thời tiết, Nhà hàng).
├── routing_logic.py     # Xây dựng đồ thị đường đi và áp dụng thuật toán Dijkstra tìm khoảng cách thực tế.
└── README.md            # Tài liệu dự án
```
---
## 🚀 Hướng dẫn Cài đặt & Khởi chạy
1. Yêu cầu hệ thống
Đảm bảo bạn đã cài đặt Python 3.8 trở lên.

2. Cài đặt thư viện
Bạn cần cài đặt các thư viện phụ thuộc bằng pip:
```bash
pip install streamlit scikit-fuzzy numpy requests geopy folium streamlit-folium streamlit-option-menu streamlit-searchbox
```

3. Cấu hình API Keys (Quan trọng)
Trong file fuzzy_logic.py, dự án đang sử dụng các API key cho LocationIQ và Geoapify.
(Khuyến nghị: Thay vì để key cứng trong code, hãy thiết lập chúng qua Environment Variables hoặc Streamlit Secrets nếu bạn định deploy).
```bash
LOCATIONIQ_API_KEY = "your_locationiq_api_key"
GEOAPIFY_API_KEY = "your_geoapify_api_key"
```

4. Khởi chạy ứng dụng
Mở terminal tại thư mục chứa dự án và chạy lệnh:
```bash
streamlit run main.py
```
Ứng dụng sẽ tự động mở trên trình duyệt tại địa chỉ: http://localhost:8501

## 💡 Hướng dẫn sử dụng
Cấp quyền vị trí: Nhấn nút "📡 Lấy vị trí hiện tại" hoặc nhập trực tiếp tên đường vào thanh tìm kiếm. Bạn cũng có thể click trực tiếp lên bản đồ để chọn vị trí.

Nhập tình trạng cá nhân: Kéo thanh trượt để chọn ngân sách, độ đói, thời gian và mục tiêu ăn uống.

Tìm món: Nhấn "🍜 TÌM MÓN NGAY". Hệ thống sẽ xử lý logic mờ kết hợp thời tiết hiện tại khu vực của bạn để đưa ra món ăn và danh sách quán ăn gần nhất.

Tương tác: Thêm quán ăn vào mục "Yêu thích" hoặc xem lại các lần tìm kiếm ở tab "Lịch sử". (Sử dụng tài khoản demo: user / 1234 để đăng nhập).
