from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Tuple

class Account(ABC):
    """Абстрактный базовый класс для всех типов счетов"""
    
    def __init__(self, account_number: str, owner_name: str, initial_balance: float = 0):
        self.account_number = account_number
        self.owner_name = owner_name
        self._balance = initial_balance
        self._transaction_history: List[Tuple[datetime, str, float, float]] = []
        self._add_transaction("Счет открыт", initial_balance)
    
    @property
    def balance(self) -> float:
        """Текущий баланс счета"""
        return self._balance
    
    def _add_transaction(self, description: str, amount: float):
        """Добавляет запись в историю транзакций"""
        self._transaction_history.append((datetime.now(), description, amount, self._balance))
    
    def deposit(self, amount: float) -> bool:
        """Пополнение счета (кредит)"""
        if amount <= 0:
            print("Ошибка: Сумма пополнения должна быть положительной")
            return False
        
        self._balance += amount
        self._add_transaction(f"Пополнение на {amount:.2f}", amount)
        print(f"✅ Пополнение на {amount:.2f} успешно. Новый баланс: {self._balance:.2f}")
        return True
    
    def withdraw(self, amount: float) -> bool:
        """Снятие средств (дебет) - общая логика с проверкой"""
        if amount <= 0:
            print("Ошибка: Сумма снятия должна быть положительной")
            return False
        
        if self.can_withdraw(amount):
            self._balance -= amount
            self._add_transaction(f"Снятие {amount:.2f}", -amount)
            print(f"✅ Снятие {amount:.2f} успешно. Новый баланс: {self._balance:.2f}")
            return True
        else:
            print(f"❌ Ошибка: Недостаточно средств или превышен лимит. Доступно: {self.get_available_amount():.2f}")
            return False
    
    @abstractmethod
    def can_withdraw(self, amount: float) -> bool:
        """Проверяет возможность снятия суммы с учетом правил конкретного счета"""
        pass
    
    @abstractmethod
    def get_available_amount(self) -> float:
        """Возвращает доступную сумму для снятия с учетом лимитов"""
        pass
    
    def show_transaction_history(self):
        """Показывает историю операций"""
        if not self._transaction_history:
            print("История операций пуста")
            return
        
        print(f"\n--- История операций счета {self.account_number} ---")
        for dt, desc, amount, balance in self._transaction_history:
            amount_str = f"+{amount:.2f}" if amount > 0 else f"{amount:.2f}"
            print(f"{dt.strftime('%Y-%m-%d %H:%M:%S')} | {desc:20} | {amount_str:8} | Баланс: {balance:.2f}")
    
    def __str__(self):
        return f"{self.__class__.__name__}: {self.owner_name} (счет: {self.account_number}), баланс: {self._balance:.2f}"


class CheckingAccount(Account):
    """Обычный расчетный счет - можно снимать до баланса, овердрафта нет"""
    
    def can_withdraw(self, amount: float) -> bool:
        return amount <= self._balance
    
    def get_available_amount(self) -> float:
        return self._balance


class SavingsAccount(Account):
    """Сберегательный счет - есть лимит на снятие в день и комиссия за снятие"""
    
    def __init__(self, account_number: str, owner_name: str, initial_balance: float = 0, 
                 daily_withdrawal_limit: float = 1000, withdrawal_fee: float = 1):
        super().__init__(account_number, owner_name, initial_balance)
        self.daily_withdrawal_limit = daily_withdrawal_limit
        self.withdrawal_fee = withdrawal_fee  # Комиссия за снятие в процентах
        self._today_withdrawn = 0.0
        self._last_withdrawal_date = datetime.now().date()
    
    def _reset_daily_limit_if_needed(self):
        """Сбрасывает дневной лимит при наступлении нового дня"""
        today = datetime.now().date()
        if today != self._last_withdrawal_date:
            self._today_withdrawn = 0.0
            self._last_withdrawal_date = today
    
    def withdraw(self, amount: float) -> bool:
        """Переопределяем метод для учета комиссии и дневного лимита"""
        if amount <= 0:
            print("Ошибка: Сумма снятия должна быть положительной")
            return False
        
        self._reset_daily_limit_if_needed()
        
        # Рассчитываем сумму с комиссией
        fee = amount * (self.withdrawal_fee / 100)
        total_amount = amount + fee
        
        if self.can_withdraw(total_amount):
            self._balance -= total_amount
            self._today_withdrawn += amount
            self._add_transaction(f"Снятие {amount:.2f} (комиссия {fee:.2f})", -total_amount)
            print(f"✅ Снятие {amount:.2f} с комиссией {fee:.2f} успешно. Новый баланс: {self._balance:.2f}")
            return True
        else:
            print(f"❌ Ошибка: Невозможно снять {amount:.2f}. Доступно: {self.get_available_amount():.2f}")
            return False
    
    def can_withdraw(self, amount: float) -> bool:
        self._reset_daily_limit_if_needed()
        return (amount <= self._balance and 
                self._today_withdrawn + amount <= self.daily_withdrawal_limit)
    
    def get_available_amount(self) -> float:
        self._reset_daily_limit_if_needed()
        remaining_daily = self.daily_withdrawal_limit - self._today_withdrawn
        return min(self._balance, remaining_daily)


class BusinessAccount(Account):
    """Бизнес-счет - овердрафт до 5000 и минимальный остаток"""
    
    def __init__(self, account_number: str, owner_name: str, initial_balance: float = 0,
                 overdraft_limit: float = 5000, min_balance: float = -5000):
        super().__init__(account_number, owner_name, initial_balance)
        self.overdraft_limit = overdraft_limit
        self.min_balance = min_balance  # Минимальный допустимый баланс (отрицательный = овердрафт)
    
    def can_withdraw(self, amount: float) -> bool:
        return (self._balance - amount) >= self.min_balance
    
    def get_available_amount(self) -> float:
        return self._balance - self.min_balance


def main():
    """Демонстрация работы банкомата с разными типами счетов"""
    
    print("🏦 Добро пожаловать в банкомат!")
    print("=" * 50)
    
    # Создаем счета
    checking = CheckingAccount("CHK001", "Иван Петров", 1000)
    savings = SavingsAccount("SAV001", "Мария Сидорова", 2000, daily_withdrawal_limit=500, withdrawal_fee=2)
    business = BusinessAccount("BUS001", "ООО Ромашка", 3000, overdraft_limit=5000, min_balance=-2000)
    
    accounts = [checking, savings, business]
    
    # Демонстрация операций
    print("\n📊 Начальное состояние счетов:")
    for acc in accounts:
        print(f"  {acc}")
    
    # Операции с расчетным счетом
    print("\n" + "=" * 50)
    print("🔹 ОПЕРАЦИИ С РАСЧЕТНЫМ СЧЕТОМ")
    checking.deposit(500)
    checking.withdraw(800)
    checking.withdraw(1000)  # Должно не хватить средств
    
    # Операции со сберегательным счетом
    print("\n" + "=" * 50)
    print("🔹 ОПЕРАЦИИ С СБЕРЕГАТЕЛЬНЫМ СЧЕТОМ")
    savings.deposit(300)
    savings.withdraw(400)    # С комиссией 2% = 408 всего
    savings.withdraw(200)    # В пределах дневного лимита
    savings.withdraw(100)    # Должен превысить дневной лимит (400+200+100=700 > 500)
    
    # Операции с бизнес-счетом
    print("\n" + "=" * 50)
    print("🔹 ОПЕРАЦИИ С БИЗНЕС-СЧЕТОМ")
    business.withdraw(4000)  # В пределах овердрафта
    print(f"Текущий баланс бизнес-счета: {business.balance:.2f}")
    business.withdraw(2000)  # Превысит лимит овердрафта
    business.deposit(1000)
    
    # Показываем историю операций
    print("\n" + "=" * 50)
    checking.show_transaction_history()
    savings.show_transaction_history()
    business.show_transaction_history()
    
    # Финальный баланс
    print("\n" + "=" * 50)
    print("📊 Финальное состояние счетов:")
    for acc in accounts:
        print(f"  {acc}")
        print(f"  Доступно для снятия: {acc.get_available_amount():.2f}")
        print()


if __name__ == "__main__":
    main()
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    