import streamlit as st
import streamlit.components.v1 as components
import folium
from folium.plugins import LocateControl
from streamlit_folium import st_folium
from streamlit_option_menu import option_menu
from streamlit_searchbox import st_searchbox
import datetime
import requests

from fuzzy_logic import (
    LOCATIONIQ_API_KEY,
    build_fuzzy_system,
    get_weather_score,
    search_restaurants_overpass,
)
from routing_logic import enrich_restaurants_with_route_distance

# Cấu hình trang
st.set_page_config(page_title="ĂN CHI ĐÂY?", layout="wide", initial_sidebar_state="collapsed")

# Session state
defaults = {
    "logged_in": False, "username": "", "show_signup": False,
    "favorites": [], "history": [],
    "map_location": None,
    "selected_address": "",
    "address_confirmed": False,
    "search_results": None,
    "fuzzy_result": None,
    "restaurants": [],
    "selected_tab": "Trang chủ",
    "waiting_geo": False,
    "map_version": 0,
    "last_search_query": "",
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

DEMO_USER = "user"
DEMO_PASS = "1234"

# Đọc toạ độ GPS từ query params
_qp = st.query_params
if "geo_lat" in _qp and "geo_lon" in _qp:
    try:
        _lat = float(_qp["geo_lat"])
        _lon = float(_qp["geo_lon"])
        if not st.session_state.address_confirmed:
            st.session_state.map_location = [_lat, _lon]
            st.session_state.selected_address = f"📡 GPS ({_lat:.5f}, {_lon:.5f})"
        st.session_state.waiting_geo = False
        st.query_params.clear()
        st.rerun()
    except Exception:
        pass

# API tìm kiếm địa chỉ
@st.cache_data(ttl=60, show_spinner=False)
def search_address_api(query: str):
    if not query or len(query) < 3:
        return []
    try:
        resp = requests.get(
            "https://us1.locationiq.com/v1/autocomplete.php",
            params={"key": LOCATIONIQ_API_KEY, "q": query, "format": "json",
                    "limit": 6, "countrycodes": "vn", "accept-language": "vi"},
            timeout=5,
        )
        return [{"label": d["display_name"], "lat": float(d["lat"]), "lon": float(d["lon"])}
                for d in resp.json()]
    except Exception:
        return []


def search_nominatim(query: str):
    places = search_address_api(query)
    return [f"{place['lat']}|{place['lon']}|{place['label']}" for place in places]

# CSS
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Lexend:wght@300;400;700;900&display=swap');
html,body,[class*="css"],.stMarkdown,p,div,h1,h2,h3,h4,h5,h6{font-family:'Lexend',sans-serif!important}
.stApp{background:linear-gradient(rgba(0,0,0,.72),rgba(0,0,0,.72)),url("https://dynamic-media-cdn.tripadvisor.com/media/photo-o/2c/d5/0d/31/serving-a-variety-of.jpg?w=1400&h=800&s=1");background-size:cover;background-position:center;background-attachment:fixed}
.block-container{max-width:1250px;margin:30px auto;padding:2rem 2.5rem;background:#fff;border-radius:28px;box-shadow:0 8px 40px rgba(0,0,0,.35)}
.stButton>button{background:linear-gradient(135deg,#c1121f,#780000);color:#fff!important;border-radius:14px;font-weight:700}
.food-card{background:#fff8f0;border:1px solid rgba(255,127,0,.3);border-radius:18px;padding:18px;margin-bottom:8px;transition:.25s}
.food-card:hover{transform:translateY(-4px);border-color:rgba(255,127,0,.6)}
.food-card h4{color:#880000!important;margin:0 0 8px}
.food-card p{color:#333!important;margin:4px 0;font-size:.9rem}
.history-card{background:#f9f9f9;border-left:5px solid #800020;border-radius:14px;padding:16px;margin-bottom:14px}
#MainMenu,footer,header{visibility:hidden}
[data-testid="stSidebar"]{display:none}
</style>
""", unsafe_allow_html=True)

# Navbar
tabs = ["Trang chủ", "Tìm món ăn", "Lịch sử", "Cá nhân"]
selected = option_menu(
    menu_title=None, options=tabs,
    icons=["house","search","clock-history","person-badge"], orientation="horizontal",
    default_index=tabs.index(st.session_state.selected_tab),
    styles={
        "container":         {"background-color":"#121212","padding":"5px","border-radius":"10px"},
        "icon":              {"color":"#E0E0E0","font-size":"18px"},
        "nav-link":          {"font-size":"15px","color":"white","border-radius":"10px"},
        "nav-link-selected": {"background-color":"#800020","color":"white","font-weight":"bold"},
    }
)
st.session_state.selected_tab = selected

# Trang chủ
if selected == "Trang chủ":
    st.markdown("""
        <div style="text-align:center;padding-top:80px">
            <h1 style="font-size:70px">ĂN CHI <span style="color:#880000">ĐÂY?</span></h1>
            <p style="font-size:20px">Chào chiếc bụng mỡ đáng eo! Hãy chọn tab "Tìm món ăn" để bắt đầu nhé.</p>
        </div>""", unsafe_allow_html=True)

# Tìm món ăn
elif selected == "Tìm món ăn":
    col1, col2 = st.columns([1, 2], gap="large")

    # Cột 1: Điều kiện
    with col1:
        st.markdown("### 📍 Nhập tình trạng")
        st.markdown("---")
        budget_vnd   = st.slider("Ngân sách (VND)", 0, 2_000_000, 50_000, 10_000)
        hunger_label = st.select_slider("Mức độ đói", options=["Nhẹ","Đói","Rất đói","Chết đói"])
        hunger_map   = {"Nhẹ":1,"Đói":3,"Rất đói":6,"Chết đói":9}
        time_limit   = st.number_input("Thời gian có (phút)", 5, 120, 30)
        goal         = st.radio("Mục tiêu sức khoẻ", ["Giảm cân","Bình thường","Tăng cân"], horizontal=True)
        goal_map     = {"Giảm cân":1,"Bình thường":5,"Tăng cân":9}
        find_btn     = st.button("🍜 TÌM MÓN NGAY", use_container_width=True)

    # Cột 2: Vị trí & bản đồ
    with col2:
        st.markdown("### 🗺️ Vị trí & bản đồ")

        # Trạng thái
        if st.session_state.address_confirmed:
            st.success(f"✅ **Đã xác nhận:** {st.session_state.selected_address}")
        elif st.session_state.map_location:
            st.info(f"📡 **{st.session_state.selected_address}** — bấm Tìm món hoặc chọn địa chỉ khác.")
        elif st.session_state.waiting_geo:
            st.warning("⏳ Đang chờ quyền vị trí từ trình duyệt… hãy bấm **Allow/Cho phép**.")
        else:
            st.warning("⚠️ Chưa có vị trí. Bấm **📡 Lấy vị trí hiện tại** hoặc nhập địa chỉ, hoặc **click thẳng lên bản đồ**.")

        # Nút GPS
        if st.button("📡 Lấy vị trí hiện tại", use_container_width=False):
            st.session_state.waiting_geo = True
            components.html("""
                <script>
                (function() {
                    if (!navigator.geolocation) {
                        alert("Trình duyệt không hỗ trợ GPS.");
                        return;
                    }
                    navigator.geolocation.getCurrentPosition(
                        function(pos) {
                            var lat = pos.coords.latitude.toFixed(6);
                            var lon = pos.coords.longitude.toFixed(6);
                            var url = new URL(window.parent.location.href);
                            url.searchParams.set("geo_lat", lat);
                            url.searchParams.set("geo_lon", lon);
                            window.parent.location.replace(url.toString());
                        },
                        function(err) {
                            alert("Không lấy được vị trí: " + err.message +
                                  "\\nVào Settings trình duyệt → cho phép vị trí cho trang này.");
                        },
                        {enableHighAccuracy: true, timeout: 10000, maximumAge: 0}
                    );
                })();
                </script>
            """, height=0)

        # Autocomplete địa chỉ
        selected_place = st_searchbox(
            search_nominatim,
            placeholder="🔍 Nhập tên đường, chợ, địa điểm...",
            key="map_searchbox",
            debounce=800,
        )

        if selected_place:
            try:
                lat_str, lon_str, label_str = selected_place.split("|", 2)
                normalized_label = label_str.strip().lower()
                if normalized_label != st.session_state.selected_address.strip().lower():
                    st.session_state.map_location = [float(lat_str), float(lon_str)]
                    st.session_state.selected_address = label_str
                    st.session_state.address_confirmed = True
                    st.session_state.restaurants = []
                    st.session_state.fuzzy_result = None
                    st.session_state.search_results = None
                    st.session_state.last_search_query = normalized_label
                    st.session_state.map_version += 1
                    st.rerun()
            except Exception:
                st.error("Lỗi dữ liệu địa chỉ. Vui lòng thử lại!")

        # Bản đồ
        map_center = st.session_state.map_location or [16.0, 108.0]
        zoom       = 16 if st.session_state.map_location else 5

        m = folium.Map(location=map_center, zoom_start=zoom)
        LocateControl(position="bottomright", auto_start=False).add_to(m)

        if st.session_state.map_location:
            folium.Marker(
                st.session_state.map_location,
                tooltip="📍 Vị trí của bạn",
                icon=folium.Icon(color="red", icon="home")
            ).add_to(m)

        for r in st.session_state.restaurants:
            folium.Marker(
                [r["lat"], r["lon"]],
                tooltip=r["name"],
                popup=folium.Popup(
                    f"<b>🍴 {r['name']}</b><br>📏 {r['distance']}m<br>🍽️ {r['cuisine']}",
                    max_width=250),
                icon=folium.Icon(color="blue", icon="cutlery")
            ).add_to(m)

        map_data = st_folium(
            m,
            height=460,
            use_container_width=True,
            key=f"main_map_{st.session_state.map_version}",
        )

        # Click bản đồ để đặt vị trí
        if map_data and map_data.get("last_clicked"):
            clicked = map_data["last_clicked"]
            new_loc = [clicked["lat"], clicked["lng"]]
            if new_loc != st.session_state.map_location:
                st.session_state.map_location     = new_loc
                st.session_state.selected_address = f"📌 Click bản đồ ({clicked['lat']:.5f}, {clicked['lng']:.5f})"
                st.session_state.address_confirmed = True
                st.session_state.restaurants = []
                st.session_state.fuzzy_result = None
                st.session_state.map_version += 1
                st.rerun()

    # Xử lý tìm món
    if find_btn:
        if not st.session_state.map_location:
            st.error("❌ Chưa có vị trí! Bấm 'Lấy vị trí hiện tại', nhập địa chỉ, hoặc click bản đồ.")
            st.stop()

        with st.spinner("🔍 Đang tính toán..."):
            lat, lon = st.session_state.map_location
            w_score, temp, precip, w_label = get_weather_score(lat, lon)

            food_sim = build_fuzzy_system()
            food_sim.input["budget"]         = float(budget_vnd)
            food_sim.input["hunger_level"]   = float(hunger_map[hunger_label])
            food_sim.input["weather"]        = float(w_score)
            food_sim.input["time_available"] = float(min(time_limit, 60))
            food_sim.input["health_goal"]    = float(goal_map[goal])
            try:
                food_sim.compute()
            except Exception as e:
                st.error(f"Lỗi fuzzy: {e}"); st.stop()

            fuzzy_out = {
                "price":    min(food_sim.output.get("price", budget_vnd), budget_vnd),
                "calories": food_sim.output.get("calories", 400),
                "meal_types": {k: food_sim.output.get(k, 0)
                               for k in ["snack","fast_food","full_meal","healthy_meal"]},
                "cuisines":   {k: food_sim.output.get(k, 0)
                               for k in ["vietnamese","japanese","korean","western","drink","dessert"]},
                "weather_str": f"{w_label} — {temp}°C, mưa {precip}mm" if temp is not None else "",
            }
            top_cuisine = max(fuzzy_out["cuisines"],  key=fuzzy_out["cuisines"].get)
            top_meal    = max(fuzzy_out["meal_types"], key=fuzzy_out["meal_types"].get)

            restaurants = search_restaurants_overpass(
                lat, lon, food_sim.output.get("restaurant", 3.0),
                top_cuisine, top_meal, top_n=10, budget_vnd=budget_vnd)
            restaurants = enrich_restaurants_with_route_distance(lat, lon, restaurants)

            st.session_state.fuzzy_result = fuzzy_out
            st.session_state.restaurants  = restaurants
            st.session_state.history.insert(0, {
                "time":      datetime.datetime.now().strftime("%d/%m/%Y %H:%M"),
                "mon": [r["name"] for r in restaurants] if restaurants else [top_cuisine],
                "ngan_sach": f"{budget_vnd:,}đ",
                "doi":       hunger_label, "goal": goal,
            })
        st.rerun()

    # Kết quả
    if st.session_state.fuzzy_result:
        st.markdown("---")
        fo = st.session_state.fuzzy_result
        if fo["weather_str"]: st.info(fo["weather_str"])

        meal_icons    = {"snack":"🍿","fast_food":"🍔","full_meal":"🍱","healthy_meal":"🥗"}
        cuisine_icons = {"vietnamese":"🇻🇳","japanese":"🇯🇵","korean":"🇰🇷","western":"🍕","drink":"🧋","dessert":"🍰"}
        top_meal = max(fo["meal_types"], key=fo["meal_types"].get)
        top_cui  = max(fo["cuisines"],   key=fo["cuisines"].get)

        c1,c2,c3 = st.columns(3)
        c1.metric("💰 Mức giá gợi ý", f"{fo['price']:,.0f} VNĐ")
        c2.metric("🔥 Calories",       f"{fo['calories']:.0f} kcal")
        c3.metric("🍽️ Loại bữa",      f"{meal_icons.get(top_meal,'')} {top_meal}")
        st.markdown(f"**🌏 Cuisine:** {cuisine_icons.get(top_cui,'')} **{top_cui}** ({fo['cuisines'][top_cui]:.1f}/10)")
        st.markdown("### 🏪 Quán ăn gợi ý gần bạn")

        res_list = st.session_state.restaurants
        if not res_list:
            st.warning("⚠️ Không tìm thấy quán nào. Thử đổi địa chỉ hoặc điều kiện nhé!")
        else:
            cols = st.columns(min(len(res_list[:5]), 5))
            for i, (col, r) in enumerate(zip(cols, res_list[:5])):
                with col:
                    st.markdown(f"""
                    <div class="food-card">
                        <h4>🍴 {r['name']}</h4>
                        <p>📏 Cách {r['distance']}m</p>
                        <p>🍽️ {r['cuisine']}</p>
                        {"<p>📍 "+r['address']+"</p>" if r['address'] else ""}
                        {"<p>📞 "+r['phone']+"</p>" if r['phone'] != '—' else ""}
                    </div>""", unsafe_allow_html=True)
                    if st.button("❤️ Yêu thích", key=f"fav_{i}"):
                        if r["name"] not in st.session_state.favorites:
                            st.session_state.favorites.append(r["name"])
                            st.success(f"Đã thêm **{r['name']}**!")
                        else:
                            st.info(f"**{r['name']}** đã có rồi.")

# Lịch sử
elif selected == "Lịch sử":
    if not st.session_state.logged_in:
        st.markdown("""<div style="text-align:center;padding:50px;border:2px dashed #800020;border-radius:15px">
            <h1 style="font-size:60px">🔒</h1>
            <h2 style="color:#800020!important">BẠN CHƯA ĐĂNG NHẬP</h2>
        </div>""", unsafe_allow_html=True)
    else:
        st.markdown("## 📜 Lịch sử gợi ý")
        if not st.session_state.history:
            st.info("Chưa có lịch sử.")
        else:
            for item in st.session_state.history:
                mon_list = item['mon'] if isinstance(item['mon'], list) else [item['mon']]
                mon_html = "".join(f"<div>🍴 {m}</div>" for m in mon_list)
                st.markdown(f"""<div class="history-card">
                    <div style="font-weight:bold;color:#800020">{mon_html}</div>
                    <div style="font-size:.9rem;color:#333">🕐 {item['time']} | 💰 {item['ngan_sach']} | 🎯 {item['goal']}</div>
                </div>""", unsafe_allow_html=True)
            if st.button("🗑️ Xoá toàn bộ"):
                st.session_state.history = []; st.rerun()

# Cá nhân
elif selected == "Cá nhân":
    if st.session_state.show_signup:
        st.markdown("""<div style="padding:40px;border:2px dashed #800020;border-radius:15px;text-align:center">
            <h3>📝 Đăng ký</h3><p>Tính năng đang phát triển!</p></div>""", unsafe_allow_html=True)
        if st.button("✕ Đóng"): st.session_state.show_signup = False; st.rerun()
    elif not st.session_state.logged_in:
        st.markdown("<h2>Đăng nhập</h2>", unsafe_allow_html=True)
        uname = st.text_input("Tên đăng nhập", placeholder="user")
        pwd   = st.text_input("Mật khẩu", type="password", placeholder="1234")
        c1,c2 = st.columns(2)
        with c1:
            if st.button("Đăng nhập", use_container_width=True):
                if uname == DEMO_USER and pwd == DEMO_PASS:
                    st.session_state.logged_in = True; st.session_state.username = uname; st.rerun()
                else: st.error("Sai tên đăng nhập hoặc mật khẩu!")
        with c2:
            if st.button("Đăng ký", use_container_width=True):
                st.session_state.show_signup = True; st.rerun()
    else:
        cl,cr = st.columns([1,2], gap="large")
        with cl:
            st.markdown(f"<h3>👤 {st.session_state.username}</h3>", unsafe_allow_html=True)
            if st.button("Đăng xuất", use_container_width=True):
                st.session_state.logged_in = False; st.session_state.username = ""; st.rerun()
        with cr:
            st.markdown("### ❤️ Món yêu thích")
            if not st.session_state.favorites:
                st.markdown('<p style="color:#888">Chưa có món nào.</p>', unsafe_allow_html=True)
            else:
                for f in st.session_state.favorites:
                    st.markdown(f'<span style="background:#fff0f0;border:1px solid #800020;border-radius:20px;padding:4px 12px;margin:4px;display:inline-block">🍜 {f}</span>', unsafe_allow_html=True)
                rm = st.selectbox("Xoá khỏi yêu thích", ["-- Chọn món --"] + st.session_state.favorites)
                if st.button("🗑️ Xoá"):
                    if rm != "-- Chọn món --": st.session_state.favorites.remove(rm); st.rerun()