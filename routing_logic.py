# -*- coding: utf-8 -*-

import heapq
import math

import requests


ROAD_FILTER = (
    "motorway|trunk|primary|secondary|tertiary|unclassified|residential|"
    "living_street|service|pedestrian|footway|path|cycleway"
)

# Tính khoảng cách haversine
def haversine_m(lat1, lon1, lat2, lon2):
    radius = 6371000
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2) ** 2
    )
    return 2 * radius * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _bbox(points, padding_deg=0.012):
    lats = [p[0] for p in points]
    lons = [p[1] for p in points]
    return (
        min(lats) - padding_deg,
        min(lons) - padding_deg,
        max(lats) + padding_deg,
        max(lons) + padding_deg,
    )

# Lấy đồ thị đường từ Overpass API
def fetch_road_graph(points):
    south, west, north, east = _bbox(points)
    query = f"""
[out:json][timeout:45];
(
  way["highway"~"{ROAD_FILTER}"]({south},{west},{north},{east});
);
out body;
>;
out skel qt;
"""
    resp = requests.post(
        "https://overpass-api.de/api/interpreter",
        data=query.encode("utf-8"),
        headers={"User-Agent": "AnChiDay-Dijkstra/1.0"},
        timeout=50,
    )
    resp.raise_for_status()
    elements = resp.json().get("elements", [])

    nodes = {}
    ways = []
    for el in elements:
        if el.get("type") == "node":
            nodes[el["id"]] = (float(el["lat"]), float(el["lon"]))
        elif el.get("type") == "way" and el.get("nodes"):
            ways.append(el["nodes"])

    graph = {node_id: [] for node_id in nodes}
    for way_nodes in ways:
        for a, b in zip(way_nodes, way_nodes[1:]):
            if a not in nodes or b not in nodes:
                continue
            lat1, lon1 = nodes[a]
            lat2, lon2 = nodes[b]
            dist = haversine_m(lat1, lon1, lat2, lon2)
            graph[a].append((b, dist))
            graph[b].append((a, dist))

    return nodes, graph

# Tìm node gần nhất
def nearest_node(nodes, lat, lon):
    if not nodes:
        return None
    return min(
        nodes,
        key=lambda node_id: haversine_m(lat, lon, nodes[node_id][0], nodes[node_id][1]),
    )

# Thuật toán Dijkstra
def dijkstra(graph, start):
    distances = {start: 0.0}
    queue = [(0.0, start)]

    while queue:
        current_dist, node = heapq.heappop(queue)
        if current_dist > distances.get(node, float("inf")):
            continue
        for neighbor, weight in graph.get(node, []):
            next_dist = current_dist + weight
            if next_dist < distances.get(neighbor, float("inf")):
                distances[neighbor] = next_dist
                heapq.heappush(queue, (next_dist, neighbor))

    return distances

# Tính khoảng cách đường đi thực tế
def enrich_restaurants_with_route_distance(start_lat, start_lon, restaurants):
    if not restaurants:
        return restaurants

    points = [(start_lat, start_lon)] + [(r["lat"], r["lon"]) for r in restaurants]
    try:
        nodes, graph = fetch_road_graph(points)
    except Exception:
        return restaurants
    start_node = nearest_node(nodes, start_lat, start_lon)
    if start_node is None:
        return restaurants

    shortest = dijkstra(graph, start_node)
    enriched = []
    for restaurant in restaurants:
        item = restaurant.copy()
        target_node = nearest_node(nodes, item["lat"], item["lon"])
        route_distance = shortest.get(target_node, float("inf"))
        if math.isfinite(route_distance):
            item["aerial_distance"] = item.get("distance")
            item["distance"] = round(route_distance)
            item["distance_type"] = "route"
        enriched.append(item)

    enriched.sort(key=lambda item: (item.get("_rank", float("inf")), item["distance"]))
    return enriched