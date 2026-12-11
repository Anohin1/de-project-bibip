import os
from models import Car, CarFullInfo, CarStatus, Model, ModelSaleStats, Sale
from sortedcontainers import SortedDict


ROW_SIZE = 500   # полезная длина записи в символах
STRIDE = ROW_SIZE + 1  # + \n


class CarService:
    def __init__(self, root_directory_path: str) -> None:
        self.root_directory_path = root_directory_path
        self.cars_path = os.path.join(root_directory_path, "cars.txt")
        self.cars_index_path = os.path.join(root_directory_path, "cars_index.txt")
        self.models_path = os.path.join(root_directory_path, "models.txt")
        self.models_index_path = os.path.join(root_directory_path, "models_index.txt")
        os.makedirs(root_directory_path, exist_ok=True)
        # Индексы в памяти: SortedDict[ключ] = номер строки. Файлы маленькие,
        # грузим их целиком — как и положено индексу.
        self.cars_index = self._load_index(self.cars_index_path)
        self.models_index = self._load_index(self.models_index_path)

    # ---------- приватные помощники ----------

    @staticmethod
    def _load_index(path: str) -> SortedDict:
        """Строки 'ключ;номер_строки' -> SortedDict (отсортирован по ключу)."""
        index = SortedDict()
        if not os.path.exists(path):
            return index
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                key, line_number = line.split(";")
                index[key] = int(line_number)
        return index

    @staticmethod
    def _save_index(path: str, index: SortedDict) -> None:
        """Перезаписывает индексный файл из памяти. Итерация по SortedDict
        идёт по возрастанию ключей, поэтому файл всегда отсортирован."""
        with open(path, "w", encoding="utf-8") as f:
            for key, line_number in index.items():
                f.write(f"{key};{line_number}\n")

    @staticmethod
    def _next_line_number(data_path: str) -> int:
        """Номер новой строки = число уже записанных строк в файле данных."""
        if not os.path.exists(data_path):
            return 0
        return os.path.getsize(data_path) // STRIDE

    def _append_index(self, index: SortedDict, path: str, key: str, line_number: int) -> None:
        if key in index:
            raise ValueError(f"Запись с ключом {key!r} уже существует")
        index[key] = line_number  # SortedDict сам вставит в отсортированную позицию
        self._save_index(path, index)

    @staticmethod
    def _format_price(price) -> str:
        # Decimal -> строка с точкой: '2276,65' -> '2276.65'
        return str(price).replace(" ", "").replace(",", ".")

    
    # Задание 1. Сохранение автомобилей и моделей
    def add_model(self, model: Model) -> Model:
        row = ";".join([str(model.id), model.name, model.brand])
        line_number = self._next_line_number(self.models_path)
        with open(self.models_path, "a", encoding="utf-8") as f:
            f.write(row.ljust(ROW_SIZE) + "\n")
        self._append_index(self.models_index, self.models_index_path, str(model.id), line_number)
        return model

    # Задание 1. Сохранение автомобилей и моделей
    def add_car(self, car: Car) -> Car:
        row = ";".join([
            car.vin,
            str(car.model),
            self._format_price(car.price),
            car.date_start.isoformat(),
            str(car.status),
        ])
        line_number = self._next_line_number(self.cars_path)
        with open(self.cars_path, "a", encoding="utf-8") as f:
            f.write(row.ljust(ROW_SIZE) + "\n")
        self._append_index(self.cars_index, self.cars_index_path, car.vin, line_number)
        return car

    # Задание 2. Сохранение продаж.
    def sell_car(self, sale: Sale) -> Car:
        raise NotImplementedError

    # Задание 3. Доступные к продаже
    def get_cars(self, status: CarStatus) -> list[Car]:
        raise NotImplementedError

    # Задание 4. Детальная информация
    def get_car_info(self, vin: str) -> CarFullInfo | None:
        raise NotImplementedError

    # Задание 5. Обновление ключевого поля
    def update_vin(self, vin: str, new_vin: str) -> Car:
        raise NotImplementedError

    # Задание 6. Удаление продажи
    def revert_sale(self, sales_number: str) -> Car:
        raise NotImplementedError

    # Задание 7. Самые продаваемые модели
    def top_models_by_sales(self) -> list[ModelSaleStats]:
        raise NotImplementedError
