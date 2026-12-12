import os
from models import Car, CarFullInfo, CarStatus, Model, ModelSaleStats, Sale
from sortedcontainers import SortedDict
from datetime import datetime
from decimal import Decimal

ROW_SIZE = 500   # длина строки в символах
STRIDE = ROW_SIZE + 1  # + \n


class CarService:
    def __init__(self, root_directory_path: str) -> None:
        self.root_directory_path = root_directory_path
        self.cars_path = os.path.join(root_directory_path, "cars.txt")
        self.cars_index_path = os.path.join(
            root_directory_path, "cars_index.txt")
        self.models_path = os.path.join(root_directory_path, "models.txt")
        self.models_index_path = os.path.join(
            root_directory_path, "models_index.txt")
        self.sales_path = os.path.join(root_directory_path, "sales.txt")
        self.sales_index_path = os.path.join(
            root_directory_path, "sales_index.txt")
        os.makedirs(root_directory_path, exist_ok=True)
        # Индексы в памяти: SortedDict[ключ] = номер строки. Файлы маленькие,
        # грузим их целиком.
        self.cars_index = self._load_index(self.cars_index_path)
        self.models_index = self._load_index(self.models_index_path)
        self.sales_index = self._load_index(self.sales_index_path)

    # ---------- защищённые методы ----------

    @staticmethod
    def _load_index(path: str) -> SortedDict:
        """Строки 'ключ;номер_строки' -> SortedDict (отсортирован по ключу)."""
        index: SortedDict[str, int] = SortedDict()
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
        # SortedDict сам вставит в отсортированную позицию
        index[key] = line_number
        self._save_index(path, index)

    @staticmethod
    def _format_price(price) -> str:
        # Decimal -> строка с точкой: '2276, 65' -> '2276.65'
        # самое важное это убрать пробел, ну и "," на "." поменять - для преобразования типов
        return str(price).replace(" ", "").replace(",", ".")

    @staticmethod
    def _read_row(path: str, line_number: int) -> str:
        """Читает одну запись фиксированной длины по номеру строки."""
        with open(path, "r", encoding="utf-8") as f:
            f.seek(line_number * STRIDE)
            return f.read(ROW_SIZE)

    @staticmethod
    def _write_row_at(path: str, line_number: int, row: str) -> None:
        """Перезаписывает существующую запись на её месте в файле."""
        payload = row.ljust(ROW_SIZE)
        if len(payload) > ROW_SIZE:
            raise ValueError(f"Запись длиннее {ROW_SIZE} символов: {row!r}")
        with open(path, "r+", encoding="utf-8") as f:
            f.seek(line_number * STRIDE)
            f.write(payload + "\n")

    def _parse_car(self, raw: str) -> Car:
        # rstrip обрезает лишние пробелы
        fields = raw.rstrip().split(";")
        return Car(
            vin=fields[0],
            model=int(fields[1]),
            price=Decimal(fields[2]),
            date_start=datetime.fromisoformat(fields[3]),
            status=CarStatus(fields[4]),
        )

    def _format_car(self, car: Car) -> str:
        return ";".join([
            car.vin,
            str(car.model),
            self._format_price(car.price),
            car.date_start.isoformat(),
            str(car.status),
        ])

    def _iter_rows(self, path: str):
        """Итератор по строкам файла: (номер строки, строка целиком)."""
        if not os.path.exists(path):
            return
        with open(path, "r", encoding="utf-8") as f:
            for line_number, line in enumerate(f):
                yield line_number, line

    def _parse_model(self, raw: str) -> Model:
        """Строка из models.txt -> объект Model."""
        fields = raw.rstrip().split(";")
        return Model(
            id=int(fields[0]),
            name=fields[1],
            brand=fields[2],
        )

    def _parse_sale(self, raw: str) -> Sale:
        """Строка из sales.txt -> объект Sale."""
        fields = raw.rstrip().split(";")
        return Sale(
            sales_number=fields[0],
            car_vin=fields[1],
            cost=Decimal(fields[2]),
            sales_date=datetime.fromisoformat(fields[3]),
        )

    # Задание 1. Сохранение автомобилей и моделей

    def add_model(self, model: Model) -> Model:
        row = ";".join([str(model.id), model.name, model.brand])
        line_number = self._next_line_number(self.models_path)
        with open(self.models_path, "a", encoding="utf-8") as f:
            f.write(row.ljust(ROW_SIZE) + "\n")
        self._append_index(self.models_index,
                           self.models_index_path, str(model.id), line_number)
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
        self._append_index(
            self.cars_index, self.cars_index_path, car.vin, line_number)
        return car

    # Задание 2. Сохранение продаж.
    def sell_car(self, sale: Sale) -> Car:
        # Шаг 0. Проверяем, что машина существует (по индексу в памяти).
        if sale.car_vin not in self.cars_index:
            raise ValueError(f"Автомобиль с VIN {sale.car_vin!r} не найден")
        car_line_number = self.cars_index[sale.car_vin]

        # Шаг 2. Читаем машину из cars.txt по номеру строки из индекса.
        car = self._parse_car(self._read_row(self.cars_path, car_line_number))

        # Шаг 1. Записываем продажу в sales.txt и sales_index.txt.
        sale_row = ";".join([
            sale.sales_number,
            sale.car_vin,
            self._format_price(sale.cost),
            sale.sales_date.isoformat(),
        ])
        sale_line_number = self._next_line_number(self.sales_path)
        with open(self.sales_path, "a", encoding="utf-8") as f:
            f.write(sale_row.ljust(ROW_SIZE) + "\n")
        self._append_index(self.sales_index, self.sales_index_path,
                           sale.sales_number, sale_line_number)

        # Шаг 3. Меняем статус на sold.
        car.status = CarStatus.sold

        # Шаг 4. Перезаписываем строку машины в cars.txt на той же позиции.
        self._write_row_at(self.cars_path, car_line_number,
                           self._format_car(car))
        return car

    # Задание 3. Доступные к продаже
    def get_cars(self, status: CarStatus) -> list[Car]:
        result: list[Car] = []
        for _, line in self._iter_rows(self.cars_path):
            if not line.strip():
                continue
            car = self._parse_car(line)
            if car.status == status:
                result.append(car)
        return result

    # Задание 4. Вывод детальной информации
    def get_car_info(self, vin: str) -> CarFullInfo | None:
        # Шаг 1. Читаем автомобиль: индекс -> номер строки -> запись из cars.txt.
        if vin not in self.cars_index:
            return None
        car = self._parse_car(
            self._read_row(self.cars_path, self.cars_index[vin])
        )

        # Шаг 2. Джойн со справочником моделей: model -> models_index -> models.txt.
        model = None
        if str(car.model) in self.models_index:
            model = self._parse_model(
                self._read_row(self.models_path,
                               self.models_index[str(car.model)])
            )

        # Шаг 3. Джойн с продажами — только если машина продана.
        sales_date = None
        sales_cost = None
        if car.status == CarStatus.sold:
            for _, line in self._iter_rows(self.sales_path):
                if not line.strip():
                    continue
                sale = self._parse_sale(line)
                if sale.car_vin == vin:
                    # если продаж несколько — берём самую позднюю
                    if sales_date is None or sale.sales_date > sales_date:
                        sales_date = sale.sales_date
                        sales_cost = sale.cost

        # Шаг 4. Собираем результат из трёх сущностей.
        return CarFullInfo(
            vin=car.vin,
            car_model_name=model.name if model else "",
            car_model_brand=model.brand if model else "",
            price=car.price,
            date_start=car.date_start,
            status=car.status,
            sales_date=sales_date,
            sales_cost=sales_cost,
        )

    # Задание 5. Обновление ключевого поля
    def update_vin(self, vin: str, new_vin: str) -> Car:
        # Шаг 1. Читаем автомобиль: индекс -> номер строки -> запись.
        if vin not in self.cars_index:
            raise ValueError(f"Автомобиль с VIN {vin!r} не найден")
        line_number = self.cars_index[vin]
        car = self._parse_car(self._read_row(self.cars_path, line_number))

        # Шаг 2. Обновляем VIN-код в объекте.
        car.vin = new_vin

        # Шаг 3. Записываем данные на то же место в cars.txt.
        self._write_row_at(self.cars_path, line_number, self._format_car(car))

        # Шаг 4. Перестраиваем индекс: старый ключ убрать, новый добавить.
        del self.cars_index[vin]
        self.cars_index[new_vin] = line_number
        # SortedDict сам держит порядок по ключу, поэтому доп. сортировка не нужна.
        self._save_index(self.cars_index_path, self.cars_index)
        return car

    # Задание 6. Удаление продажи
    def revert_sale(self, sales_number: str) -> Car:
        # Шаг 1. Находим продажу по ключу через индекс.
        if sales_number not in self.sales_index:
            raise ValueError(f"Продажа {sales_number!r} не найдена")
        sale_line_number = self.sales_index[sales_number]
        sale = self._parse_sale(self._read_row(self.sales_path, sale_line_number))

        # Шаг 2. Читаем машину и возвращаем ей статус available.
        car_line_number = self.cars_index[sale.car_vin]
        car = self._parse_car(self._read_row(self.cars_path, car_line_number))
        car.status = CarStatus.available
        self._write_row_at(self.cars_path, car_line_number, self._format_car(car))

        # Шаг 3. Отменяем продажу: затираем её пробелами на месте.
        self._write_row_at(self.sales_path, sale_line_number, "")

        # Шаг 4. Убираем ключ из индекса продаж и сохраняем sales_index.
        del self.sales_index[sales_number]
        self._save_index(self.sales_index_path, self.sales_index)
        return car

    # Задание 7. Самые продаваемые модели
    def top_models_by_sales(self) -> list[ModelSaleStats]:
        # Шаг 1. Словарь: id модели -> [количество продаж, суммарная стоимость продаж].
        stats: dict[int, list] = {}

        # Шаг 2-3. Построчно читаем sales.txt и инкрементируем счётчики.
        for _, line in self._iter_rows(self.sales_path):
            if not line.strip():
                continue  # отменённые (затёртые) продажи пропускаем
            sale = self._parse_sale(line)
            car = self._parse_car(
                self._read_row(self.cars_path, self.cars_index[sale.car_vin])
            )
            if car.model not in stats:
                stats[car.model] = [0, Decimal("0")]
            stats[car.model][0] += 1
            stats[car.model][1] += sale.cost

        # Шаг 4. Сортировка: по количеству убыв., при равенстве — по цене убыв.
        ranked = sorted(
            stats.items(),
            key=lambda item: (-item[1][0], -item[1][1]),
        )

        # Шаг 5. Берём первые 3.
        top = ranked[:3]

        # Шаг 6. Для каждой модели читаем справочник: индекс -> models.txt.
        result: list[ModelSaleStats] = []
        for model_id, (count, _) in top:
            model = self._parse_model(
                self._read_row(self.models_path, self.models_index[str(model_id)])
            )
            result.append(ModelSaleStats(
                car_model_name=model.name,
                brand=model.brand,
                sales_number=count,
            ))
        return result
