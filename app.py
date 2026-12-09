"""Hanoi restaurant meal planner demo using CSP backtracking."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
import re
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Optional


DATA_PATH = Path(__file__).parent / "data" / "restaurants_hanoi.csv"
MEALS = ("Bữa trưa", "Bữa phụ", "Bữa tối")
MEAL_TIMES = {"Bữa trưa": "12:00", "Bữa phụ": "15:00", "Bữa tối": "19:00"}
SNACK_CUISINES = {"Bánh mì", "Cà phê và bánh ngọt"}
MAX_CANDIDATES_PER_MEAL = 100


@dataclass(frozen=True)
class Restaurant:
    place_id: str
    name: str
    price_min: int
    price_max: int
    estimated_price: int
    cuisines: tuple[str, ...]
    payments: tuple[str, ...]
    has_parking: bool
    avg_rating: Optional[float]
    opening_hours: str
    address: str
    area: str
    slot_type: str
    is_synthetic: bool


def split_list(value: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in value.split("|") if part.strip())


def load_restaurants(path: Path = DATA_PATH) -> list[Restaurant]:
    """Read the Hanoi CSV and check the fields needed by the app."""
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy dữ liệu: {path}")

    required = {
        "place_id", "name", "price_min_vnd", "price_max_vnd", "estimated_price_vnd",
        "cuisine", "payment_methods", "has_parking", "rating", "opening_hours",
        "address", "area", "slot_type", "is_synthetic",
    }
    restaurants: list[Restaurant] = []
    seen_ids: set[str] = set()

    with path.open("r", encoding="utf-8-sig", newline="") as data_file:
        reader = csv.DictReader(data_file)
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError("CSV thiếu cột: " + ", ".join(sorted(missing)))

        for row in reader:
            place_id = (row.get("place_id") or "").strip()
            if not place_id or place_id in seen_ids:
                continue
            seen_ids.add(place_id)
            try:
                price_min = int(row["price_min_vnd"])
                price_max = int(row["price_max_vnd"])
                estimated = int(row["estimated_price_vnd"])
                rating_text = (row.get("rating") or "").strip()
                rating = float(rating_text) if rating_text else None
            except (TypeError, ValueError) as error:
                raise ValueError(f"Dữ liệu giá hoặc rating không hợp lệ ở {place_id}.") from error

            if price_min < 0 or price_max < price_min or not price_min <= estimated <= price_max:
                raise ValueError(f"Khoảng giá không hợp lệ ở {place_id}.")
            if rating is not None and not 0 <= rating <= 5:
                raise ValueError(f"Rating phải nằm trong thang 0–5 ở {place_id}.")

            restaurants.append(
                Restaurant(
                    place_id=place_id,
                    name=(row.get("name") or "Chưa có tên").strip(),
                    price_min=price_min,
                    price_max=price_max,
                    estimated_price=estimated,
                    cuisines=split_list(row.get("cuisine") or ""),
                    payments=split_list(row.get("payment_methods") or ""),
                    has_parking=(row.get("has_parking") or "").strip().lower() == "true",
                    avg_rating=rating,
                    opening_hours=(row.get("opening_hours") or "Chưa có dữ liệu").strip(),
                    address=(row.get("address") or "Chưa có địa chỉ").strip(),
                    area=(row.get("area") or "Hà Nội").strip(),
                    slot_type=(row.get("slot_type") or "Bữa chính").strip(),
                    is_synthetic=(row.get("is_synthetic") or "true").strip().lower() == "true",
                )
            )

    if not restaurants:
        raise ValueError("Tệp dữ liệu không có quán hợp lệ.")
    return restaurants


def open_at(opening_hours: str, time_text: str) -> bool:
    """Check a time against the simple daily ranges used in this demo CSV."""
    if "24 giờ" in opening_hours:
        return True
    target = int(time_text[:2]) * 60 + int(time_text[3:])
    ranges = re.findall(r"(\d{2}:\d{2})\s*[–-]\s*(\d{2}:\d{2})", opening_hours)
    for start_text, end_text in ranges:
        start = int(start_text[:2]) * 60 + int(start_text[3:])
        end = int(end_text[:2]) * 60 + int(end_text[3:])
        if start <= target <= end:
            return True
    return False


def _preference_score(
    restaurant: Restaurant,
    preferred_cuisine: Optional[str],
    preferred_payment: Optional[str],
) -> float:
    rating = restaurant.avg_rating or 0.0
    cuisine_match = bool(
        preferred_cuisine
        and preferred_cuisine.casefold() in {item.casefold() for item in restaurant.cuisines}
    )
    payment_match = bool(
        preferred_payment
        and preferred_payment.casefold() in {item.casefold() for item in restaurant.payments}
    )
    return rating + (2.0 if cuisine_match else 0.0) + (1.0 if payment_match else 0.0)


def find_recommendations(
    restaurants: list[Restaurant],
    max_budget: int,
    preferred_cuisine: Optional[str] = None,
    preferred_payment: Optional[str] = None,
    require_parking: bool = False,
    limit: int = 3,
) -> tuple[list[dict], dict[str, int], dict[str, int]]:
    """Find high-ranking three-meal plans with backtracking and forward checks."""
    domains: dict[str, list[Restaurant]] = {}
    for meal in MEALS:
        meal_time = MEAL_TIMES[meal]
        candidates = []
        for restaurant in restaurants:
            if require_parking and not restaurant.has_parking:
                continue
            if restaurant.estimated_price > max_budget:
                continue
            if not open_at(restaurant.opening_hours, meal_time):
                continue
            if meal == "Bữa phụ" and restaurant.slot_type != "Bữa phụ":
                continue
            if meal != "Bữa phụ" and restaurant.slot_type != "Bữa chính":
                continue
            candidates.append(restaurant)
        candidates.sort(
            key=lambda r: (
                _preference_score(r, preferred_cuisine, preferred_payment),
                r.avg_rating or 0,
                -r.estimated_price,
            ),
            reverse=True,
        )
        domains[meal] = candidates[:MAX_CANDIDATES_PER_MEAL]

    domain_sizes = {meal: len(values) for meal, values in domains.items()}
    stats = {
        "search_nodes": 0,
        "budget_prunes": 0,
        "duplicate_prunes": 0,
        "forward_check_prunes": 0,
        "feasible_plans": 0,
        "candidate_pool_limit": MAX_CANDIDATES_PER_MEAL,
    }
    if any(not values for values in domains.values()):
        return [], stats, domain_sizes

    best_plans: list[dict] = []

    def search(index: int, assignment: dict[str, Restaurant], total: int) -> None:
        if index == len(MEALS):
            stats["feasible_plans"] += 1
            rating_total = sum(r.avg_rating or 0.0 for r in assignment.values())
            cuisine_matches = sum(
                1 for r in assignment.values()
                if preferred_cuisine and preferred_cuisine.casefold()
                in {item.casefold() for item in r.cuisines}
            )
            payment_matches = sum(
                1 for r in assignment.values()
                if preferred_payment and preferred_payment.casefold()
                in {item.casefold() for item in r.payments}
            )
            score = rating_total + 2 * cuisine_matches + payment_matches
            best_plans.append({
                "assignment": dict(assignment),
                "total_price": total,
                "score": score,
                "rating_total": rating_total,
                "cuisine_matches": cuisine_matches,
                "payment_matches": payment_matches,
            })
            best_plans.sort(
                key=lambda plan: (plan["score"], plan["rating_total"], -plan["total_price"]),
                reverse=True,
            )
            del best_plans[limit:]
            return

        meal = MEALS[index]
        used_ids = {r.place_id for r in assignment.values()}
        for restaurant in domains[meal]:
            stats["search_nodes"] += 1
            if restaurant.place_id in used_ids:
                stats["duplicate_prunes"] += 1
                continue
            next_total = total + restaurant.estimated_price
            if next_total > max_budget:
                stats["budget_prunes"] += 1
                continue
            next_assignment = dict(assignment)
            next_assignment[meal] = restaurant

            # Forward check: every remaining meal must retain at least one
            # unique candidate inside the remaining VND budget.
            remaining = max_budget - next_total
            used_after = used_ids | {restaurant.place_id}
            feasible = True
            for future_meal in MEALS[index + 1:]:
                if not any(
                    candidate.place_id not in used_after
                    and candidate.estimated_price <= remaining
                    for candidate in domains[future_meal]
                ):
                    stats["forward_check_prunes"] += 1
                    feasible = False
                    break
            if feasible:
                search(index + 1, next_assignment, next_total)

    search(0, {}, 0)
    return best_plans, stats, domain_sizes


def format_vnd(amount: int) -> str:
    return f"{amount:,}".replace(",", ".") + " đ"


class RecommenderApp:
    def __init__(self, root: tk.Tk, restaurants: list[Restaurant]) -> None:
        self.root = root
        self.restaurants = restaurants
        self.root.title("Gợi ý lịch ăn tại Hà Nội — CSP")
        self.root.geometry("1120x820")
        self.root.minsize(900, 650)

        style = ttk.Style()
        try:
            style.theme_use("vista")
        except tk.TclError:
            pass

        self.budget_var = tk.StringVar(value="600000")
        self.cuisine_var = tk.StringVar(value="Không ưu tiên")
        self.payment_var = tk.StringVar(value="Không ưu tiên")
        self.parking_var = tk.BooleanVar(value=False)
        self.limit_var = tk.StringVar(value="3")
        self._build_ui()

    def _build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=16)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="Gợi ý lịch ăn tại Hà Nội bằng CSP", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        ttk.Label(
            outer,
            text="Chọn quán cho bữa trưa, bữa phụ và bữa tối. Hệ thống tìm lịch trong ngân sách VND bằng Backtracking và Forward Checking.",
            wraplength=1060,
        ).pack(anchor="w", pady=(3, 8))
        ttk.Label(
            outer,
            text="BẢN DEMO: dữ liệu quán, giá, rating, giờ và tiện ích đang là mô phỏng; hãy thay bằng dữ liệu đã xác minh trước khi dùng để đi ăn thật.",
            foreground="#9a3412",
            wraplength=1060,
        ).pack(anchor="w", pady=(0, 10))

        input_box = ttk.LabelFrame(outer, text="Yêu cầu", padding=12)
        input_box.pack(fill="x", pady=(0, 10))
        input_box.columnconfigure(1, weight=1)
        input_box.columnconfigure(3, weight=1)

        ttk.Label(input_box, text="Ngân sách tối đa cho 3 bữa (VND):").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=5)
        ttk.Spinbox(input_box, from_=100000, to=5000000, increment=50000, textvariable=self.budget_var, width=14).grid(row=0, column=1, sticky="w", pady=5)

        cuisines = sorted({item for r in self.restaurants for item in r.cuisines}, key=str.casefold)
        payments = sorted({item for r in self.restaurants for item in r.payments}, key=str.casefold)
        ttk.Label(input_box, text="Ưu tiên món ăn:").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=5)
        ttk.Combobox(input_box, textvariable=self.cuisine_var, values=["Không ưu tiên", *cuisines], state="readonly", width=28).grid(row=1, column=1, sticky="ew", pady=5)
        ttk.Label(input_box, text="Ưu tiên thanh toán:").grid(row=0, column=2, sticky="w", padx=(18, 8), pady=5)
        ttk.Combobox(input_box, textvariable=self.payment_var, values=["Không ưu tiên", *payments], state="readonly", width=28).grid(row=0, column=3, sticky="ew", pady=5)
        ttk.Checkbutton(input_box, text="Yêu cầu có chỗ đỗ xe", variable=self.parking_var).grid(row=1, column=2, columnspan=2, sticky="w", padx=(18, 0), pady=5)
        ttk.Label(input_box, text="Số lịch muốn xem:").grid(row=2, column=2, sticky="e", padx=(18, 8), pady=5)
        ttk.Spinbox(input_box, from_=1, to=5, textvariable=self.limit_var, width=6).grid(row=2, column=3, sticky="w", pady=5)
        ttk.Button(outer, text="Tìm lịch gợi ý", command=self._recommend).pack(anchor="w", pady=(0, 10))

        result_box = ttk.LabelFrame(outer, text="Kết quả và dấu vết tìm kiếm", padding=8)
        result_box.pack(fill="both", expand=True)
        self.output = tk.Text(result_box, wrap="word", font=("Segoe UI", 10), height=24, state="disabled")
        scrollbar = ttk.Scrollbar(result_box, orient="vertical", command=self.output.yview)
        self.output.configure(yscrollcommand=scrollbar.set)
        self.output.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self._write_output(f"Đã nạp {len(self.restaurants)} dòng dữ liệu mô phỏng.\nNhập yêu cầu rồi bấm “Tìm lịch gợi ý”.")

    def _write_output(self, text: str) -> None:
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", text)
        self.output.configure(state="disabled")

    def _recommend(self) -> None:
        try:
            budget = int(self.budget_var.get())
            limit = int(self.limit_var.get())
            if not 100000 <= budget <= 5000000:
                raise ValueError("Ngân sách phải từ 100.000 đến 5.000.000 VND.")
            if not 1 <= limit <= 5:
                raise ValueError("Số lịch muốn xem phải từ 1 đến 5.")
        except ValueError as error:
            messagebox.showwarning("Thông tin chưa hợp lệ", str(error))
            return

        cuisine = self.cuisine_var.get()
        payment = self.payment_var.get()
        plans, stats, domain_sizes = find_recommendations(
            restaurants=self.restaurants,
            max_budget=budget,
            preferred_cuisine=None if cuisine == "Không ưu tiên" else cuisine,
            preferred_payment=None if payment == "Không ưu tiên" else payment,
            require_parking=self.parking_var.get(),
            limit=limit,
        )
        self._write_output(self._format_results(plans, stats, domain_sizes, budget))

    @staticmethod
    def _format_results(plans: list[dict], stats: dict[str, int], domain_sizes: dict[str, int], budget: int) -> str:
        lines = ["MIỀN LỰA CHỌN SAU KHI LỌC GIỜ MỞ CỬA", *(f"- {meal} lúc {MEAL_TIMES[meal]}: {count} quán" for meal, count in domain_sizes.items()), ""]
        if not plans:
            lines.extend(["Không tìm được lịch phù hợp.", "Thử tăng ngân sách, bỏ điều kiện chỗ đỗ xe hoặc chọn khung giờ khác trong dữ liệu.", ""])
        else:
            lines.append(f"{len(plans)} lịch phù hợp trong ngân sách {format_vnd(budget)}:")
            for index, plan in enumerate(plans, start=1):
                lines.append(f"\nLỊCH {index} — tổng ước tính {format_vnd(plan['total_price'])} / {format_vnd(budget)} — điểm xếp hạng {plan['score']:.1f}")
                for meal in MEALS:
                    restaurant = plan["assignment"][meal]
                    cuisine_text = ", ".join(restaurant.cuisines) or "Chưa có dữ liệu"
                    rating = f"{restaurant.avg_rating:.1f}/5" if restaurant.avg_rating is not None else "Chưa có dữ liệu"
                    lines.append(f"  {meal}: {restaurant.name} (mã {restaurant.place_id})")
                    lines.append(f"    Món: {cuisine_text} | Giá: {format_vnd(restaurant.price_min)}–{format_vnd(restaurant.price_max)}/người | Điểm: {rating}")
                    lines.append(f"    Giờ: {restaurant.opening_hours} | Khu vực: {restaurant.area}")
                    lines.append(f"    Địa chỉ: {restaurant.address}")
                    lines.append(f"    Thanh toán: {', '.join(restaurant.payments)} | Chỗ đỗ xe: {'Có' if restaurant.has_parking else 'Không'}")
                lines.append(f"  Ưu tiên khớp: {plan['cuisine_matches']} món, {plan['payment_matches']} phương thức thanh toán.")

        lines.extend([
            "", "THỐNG KÊ TÌM KIẾM",
            f"- Nhánh đã xét: {stats['search_nodes']}",
            f"- Nhánh loại do trùng quán: {stats['duplicate_prunes']}",
            f"- Nhánh loại do vượt ngân sách: {stats['budget_prunes']}",
            f"- Nhánh loại do Forward Checking: {stats['forward_check_prunes']}",
            f"- Lịch hợp lệ đã xét: {stats['feasible_plans']}",
            f"- Tối đa {stats['candidate_pool_limit']} ứng viên mỗi bữa được đưa vào tìm kiếm.",
            "", "Xếp hạng = tổng rating + 2 × số món khớp + số phương thức thanh toán khớp.",
            "Dữ liệu trong bản này là mô phỏng; hãy xác minh giờ, giá, địa chỉ và rating trước khi đến quán.",
        ])
        return "\n".join(lines)


def main() -> None:
    root = tk.Tk()
    try:
        restaurants = load_restaurants()
    except (OSError, ValueError, csv.Error) as error:
        messagebox.showerror("Không đọc được dữ liệu", str(error), parent=root)
        root.destroy()
        return
    RecommenderApp(root, restaurants)
    root.mainloop()


if __name__ == "__main__":
    main()

