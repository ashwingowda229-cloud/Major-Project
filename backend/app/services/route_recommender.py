"""
Machine Learning-Based Traffic Flow Optimization in Smart Cities
Module 13: Congestion-Aware Route Recommendation Engine
Uses NetworkX and Dijkstra's algorithm to compute shortest distance and
congestion-penalized fastest routes across the smart city road network graph.
"""

from typing import Dict, Any, List
import networkx as nx


class RouteRecommender:
    def __init__(self):
        self.graph = nx.DiGraph()
        self._build_road_network()

    def _build_road_network(self):
        """Constructs urban road graph with intersection coordinates, distances, and speed limits."""
        # Intersections (Nodes)
        nodes = {
            "INT_01": {"name": "Grand Ave & 5th St", "lat": 44.9778, "lon": -93.2650},
            "INT_02": {"name": "Grand Ave & 8th St", "lat": 44.9810, "lon": -93.2680},
            "INT_03": {"name": "Grand Ave & 12th St", "lat": 44.9850, "lon": -93.2720},
            "INT_04": {"name": "Hennepin Ave & 5th St", "lat": 44.9795, "lon": -93.2725},
            "INT_05": {"name": "Nicollet Mall & 8th St", "lat": 44.9752, "lon": -93.2710},
            "INT_06": {"name": "2nd Ave & 12th St", "lat": 44.9730, "lon": -93.2760},
        }
        for nid, data in nodes.items():
            self.graph.add_node(nid, **data)

        # Road Segments (Directed Edges): (u, v, distance_m, speed_limit_kmh, congestion_multiplier)
        # Note: Grand Ave (INT_01 -> INT_02 -> INT_03) has severe bottleneck congestion (multiplier 3.2 - 3.5)
        # Alternate corridor via Hennepin / Nicollet is free-flowing (multiplier 1.05 - 1.15)
        edges = [
            ("INT_01", "INT_02", 420, 50, 3.2, "Grand Avenue Arterial (Bottleneck)"),
            ("INT_02", "INT_01", 420, 50, 2.5, "Grand Avenue Arterial"),
            ("INT_02", "INT_03", 500, 50, 3.4, "Grand Avenue Arterial (Gridlock)"),
            ("INT_03", "INT_02", 500, 50, 2.4, "Grand Avenue Arterial"),

            ("INT_01", "INT_04", 580, 50, 1.1, "5th Street Westbound Connector"),
            ("INT_04", "INT_01", 580, 50, 1.1, "5th Street Eastbound Connector"),
            ("INT_04", "INT_05", 480, 45, 1.12, "Hennepin-Nicollet Bypass"),
            ("INT_05", "INT_04", 480, 45, 1.12, "Hennepin-Nicollet Bypass"),
            ("INT_05", "INT_06", 420, 45, 1.05, "South Commercial Link"),
            ("INT_06", "INT_05", 420, 45, 1.05, "South Commercial Link"),
            ("INT_06", "INT_03", 410, 45, 1.08, "12th Street Perimeter Access"),
            ("INT_03", "INT_06", 410, 45, 1.08, "12th Street Perimeter Access"),

            ("INT_02", "INT_05", 350, 40, 1.2, "8th Street Cross Connector"),
            ("INT_05", "INT_02", 350, 40, 1.2, "8th Street Cross Connector"),
        ]

        for u, v, dist, speed, cong_mult, street_name in edges:
            free_flow_sec = dist / (speed * 1000.0 / 3600.0)
            travel_time_sec = free_flow_sec * cong_mult
            self.graph.add_edge(
                u, v,
                distance_m=dist,
                speed_limit_kmh=speed,
                free_flow_sec=round(free_flow_sec, 1),
                congestion_mult=cong_mult,
                travel_time_sec=round(travel_time_sec, 1),
                street_name=street_name,
            )

    def get_intersections_list(self) -> List[Dict[str, Any]]:
        """Returns metadata for all available intersection nodes."""
        results = []
        for nid, data in self.graph.nodes(data=True):
            results.append({
                "id": nid,
                "name": data["name"],
                "latitude": data["lat"],
                "longitude": data["lon"],
            })
        return results

    def recommend_route(self, source_id: str = "INT_01", destination_id: str = "INT_03") -> Dict[str, Any]:
        """
        Calculates:
        1. Pure Shortest Distance Route (ignoring congestion).
        2. Dynamic Congestion-Aware Fastest Route (Dijkstra minimizing travel_time_sec).
        """
        if source_id not in self.graph or destination_id not in self.graph:
            raise ValueError(f"Invalid source ({source_id}) or destination ({destination_id}) node ID.")

        # 1. Pure Shortest Path (by physical distance)
        dist_path = nx.dijkstra_path(self.graph, source_id, destination_id, weight="distance_m")
        dist_length = nx.dijkstra_path_length(self.graph, source_id, destination_id, weight="distance_m")

        dist_travel_time = 0.0
        dist_segments = []
        for i in range(len(dist_path) - 1):
            edge_data = self.graph[dist_path[i]][dist_path[i + 1]]
            dist_travel_time += edge_data["travel_time_sec"]
            dist_segments.append({
                "from": dist_path[i],
                "to": dist_path[i + 1],
                "street": edge_data["street_name"],
                "distance_m": edge_data["distance_m"],
                "travel_time_sec": edge_data["travel_time_sec"],
                "congestion_level": "High" if edge_data["congestion_mult"] > 1.8 else "Low",
            })

        # 2. Fastest Congestion-Aware Path (by travel_time_sec)
        time_path = nx.dijkstra_path(self.graph, source_id, destination_id, weight="travel_time_sec")
        time_total_sec = nx.dijkstra_path_length(self.graph, source_id, destination_id, weight="travel_time_sec")

        time_dist_m = 0
        time_segments = []
        for i in range(len(time_path) - 1):
            edge_data = self.graph[time_path[i]][time_path[i + 1]]
            time_dist_m += edge_data["distance_m"]
            time_segments.append({
                "from": time_path[i],
                "to": time_path[i + 1],
                "street": edge_data["street_name"],
                "distance_m": edge_data["distance_m"],
                "travel_time_sec": edge_data["travel_time_sec"],
                "congestion_level": "High" if edge_data["congestion_mult"] > 1.8 else "Low",
            })

        # Coordinates for Map Polyline rendering
        coords_shortest = [[self.graph.nodes[n]["lat"], self.graph.nodes[n]["lon"]] for n in dist_path]
        coords_fastest = [[self.graph.nodes[n]["lat"], self.graph.nodes[n]["lon"]] for n in time_path]

        # Time savings
        time_saved_sec = max(0.0, round(dist_travel_time - time_total_sec, 1))
        time_saved_pct = round((time_saved_sec / max(dist_travel_time, 1.0)) * 100.0, 1)

        return {
            "source": {"id": source_id, "name": self.graph.nodes[source_id]["name"]},
            "destination": {"id": destination_id, "name": self.graph.nodes[destination_id]["name"]},
            "shortest_distance_route": {
                "path_nodes": dist_path,
                "node_names": [self.graph.nodes[n]["name"] for n in dist_path],
                "total_distance_m": dist_length,
                "estimated_travel_time_sec": round(dist_travel_time, 1),
                "estimated_travel_time_min": round(dist_travel_time / 60.0, 1),
                "segments": dist_segments,
                "coordinates": coords_shortest,
            },
            "congestion_aware_fastest_route": {
                "path_nodes": time_path,
                "node_names": [self.graph.nodes[n]["name"] for n in time_path],
                "total_distance_m": time_dist_m,
                "estimated_travel_time_sec": round(time_total_sec, 1),
                "estimated_travel_time_min": round(time_total_sec / 60.0, 1),
                "segments": time_segments,
                "coordinates": coords_fastest,
            },
            "recommendation_summary": {
                "recommended_choice": "congestion_aware_fastest_route" if time_saved_sec > 10 else "shortest_distance_route",
                "time_saved_seconds": time_saved_sec,
                "time_saved_percent": time_saved_pct,
                "extra_distance_m": max(0, time_dist_m - dist_length),
                "explanation": (
                    f"The direct arterial corridor along Grand Ave is experiencing heavy bottleneck congestion. "
                    f"Rerouting via Hennepin-Nicollet Bypass adds {max(0, time_dist_m - dist_length)} meters but saves "
                    f"{time_saved_sec} seconds ({time_saved_pct}% travel time reduction)."
                ),
            },
        }


if __name__ == "__main__":
    rr = RouteRecommender()
    print("Nodes:", len(rr.graph.nodes))
    rec = rr.recommend_route("INT_01", "INT_03")
    print("Shortest route time:", rec["shortest_distance_route"]["estimated_travel_time_sec"], "s")
    print("Fastest route time:", rec["congestion_aware_fastest_route"]["estimated_travel_time_sec"], "s")
    print("Time saved:", rec["recommendation_summary"]["time_saved_seconds"], "s")
