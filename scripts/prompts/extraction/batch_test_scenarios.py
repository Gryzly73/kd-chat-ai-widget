#!/usr/bin/env python3
"""
Пакетное тестирование сценариев диалогового извлечения.

Использование:
    python batch_test_scenarios.py                          # Все сценарии из test_scenarios.json
    python batch_test_scenarios.py --file advanced_test_scenarios.json  # Из другого файла
    python batch_test_scenarios.py --category "Сложные"     # Конкретная категория
    python batch_test_scenarios.py --scenario "A1"          # Конкретный сценарий
    python batch_test_scenarios.py --output report.json     # Сохранить отчет
    
Для справки: python batch_test_scenarios.py --help
"""

import os
import sys
import json
import asyncio
import argparse
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

# Добавляем путь к корню проекта
project_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(project_root))

# Загружаем переменные окружения
from dotenv import load_dotenv
load_dotenv(project_root / '.env')

# Импортируем тестер из того же каталога
sys.path.insert(0, str(Path(__file__).parent))
from test_dialog_extraction import DialogTester


class ScenarioTester:
    """Тестер сценариев диалогового извлечения"""
    
    def __init__(self, scenarios_file: Optional[str] = None, log_file: Optional[str] = None):
        self.tester = DialogTester()
        self.results = []
        self.scenarios = []
        self.scenarios_file = scenarios_file
        self.log_file = log_file
        self.log_buffer = []  # Буфер для накопления логов
        self.load_scenarios()
    
    def load_scenarios(self):
        """Загрузить сценарии из JSON"""
        # Определяем путь к файлу со сценариями
        if self.scenarios_file:
            # Если указан пользователем - используем его (может быть относительный или абсолютный путь)
            if Path(self.scenarios_file).is_absolute():
                scenarios_path = Path(self.scenarios_file)
            else:
                # Относительный путь - сначала пробуем относительно текущей рабочей директории
                scenarios_path = Path(self.scenarios_file)
                if not scenarios_path.exists():
                    # Если не найден - пробуем относительно каталога скрипта
                    scenarios_path = Path(__file__).parent / self.scenarios_file
        else:
            # По умолчанию используем test_scenarios.json
            scenarios_path = Path(__file__).parent / 'test_scenarios.json'
        
        if not scenarios_path.exists():
            print(f"[ОШИБКА] Файл сценариев не найден: {scenarios_path}")
            print(f"   Проверьте путь к файлу")
            # Предлагаем доступные файлы
            script_dir = Path(__file__).parent
            available_files = list(script_dir.glob('*_scenarios.json')) + list(script_dir.glob('test_scenarios.json'))
            if available_files:
                print(f"   Доступные файлы со сценариями:")
                for f in available_files:
                    print(f"     - {f.name}")
            return
        
        with open(scenarios_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            self.scenarios = data.get('scenarios', [])
        
            self._log(f"Загружено {len(self.scenarios)} сценариев из файла: {scenarios_path.name}")
    
    def filter_scenarios(self, category: Optional[str] = None, scenario_id: Optional[str] = None) -> List[Dict]:
        """Отфильтровать сценарии"""
        filtered = self.scenarios
        
        if scenario_id:
            filtered = [s for s in filtered if s.get('id') == scenario_id]
        
        if category:
            filtered = [s for s in filtered if category in s.get('category', '')]
        
        return filtered
    
    def check_expectation(self, step_result: Dict[str, Any], expected: Dict[str, Any], step_num: int) -> Dict[str, Any]:
        """Проверить соответствие результата ожиданиям"""
        checks = {
            "passed": [],
            "failed": [],
            "warnings": []
        }
        
        # Проверка intent
        if 'intent' in expected:
            actual_type = step_result.get('type', 'unknown')
            actual_intent_from_result = step_result.get('intent', None)  # Если есть поле intent в результате
            
            expected_intent = expected['intent']
            
            if expected.get('initial_intent'):
                # Если ожидается переопределение intent
                if expected.get('should_redefine'):
                    # Проверяем, что финальный intent корректный
                    # Может быть в поле intent или type должен быть search_products-связанным
                    final_intent_expected = expected.get('final_intent', 'search_products')
                    # Если type указывает на search_products (ready_for_search, needs_clarification и т.д.)
                    is_search_related = final_intent_expected == 'search_products' and \
                                       actual_type in ['ready_for_search', 'needs_clarification', 'needs_user_clarification'] or \
                                       actual_intent_from_result == final_intent_expected
                    
                    if is_search_related or actual_type == final_intent_expected:
                        checks["passed"].append(f"Intent переопределен: {expected.get('initial_intent')} → {final_intent_expected}")
                    else:
                        checks["failed"].append(f"Intent не переопределен: ожидался {final_intent_expected}, получен type={actual_type}, intent={actual_intent_from_result}")
            else:
                # Обычная проверка intent
                # Если ожидается search_products, то type может быть search_products-связанным
                if expected_intent == 'search_products':
                    # search_products может вернуться как ready_for_search, needs_clarification и т.д.
                    is_search_related = actual_type in ['ready_for_search', 'needs_clarification', 'needs_user_clarification'] or \
                                      actual_intent_from_result == 'search_products' or \
                                      'extracted_fields' in step_result
                    
                    if is_search_related:
                        checks["passed"].append(f"Intent корректен: search_products (type={actual_type})")
                    else:
                        checks["failed"].append(f"Intent неверен: ожидался search_products, получен type={actual_type}, intent={actual_intent_from_result}")
                else:
                    # Для других intent (navigate, text_only, list_sections)
                    # Проверяем через type (non_search_mode) или intent в результате
                    if actual_type == "non_search_mode":
                        # Для non_search_mode проверяем intent в результате
                        if actual_intent_from_result == expected_intent:
                            checks["passed"].append(f"Intent корректен: {expected_intent}")
                        elif actual_intent_from_result:
                            checks["failed"].append(f"Intent неверен: ожидался {expected_intent}, получен {actual_intent_from_result}")
                        else:
                            # Если intent не в результате, проверяем через message (для не-поисковых режимов может не быть intent)
                            checks["warnings"].append(f"Intent проверка: type={actual_type}, ожидался {expected_intent}, но intent не найден в результате")
                    elif actual_intent_from_result == expected_intent:
                        checks["passed"].append(f"Intent корректен: {expected_intent}")
                    else:
                        checks["failed"].append(f"Intent неверен: ожидался {expected_intent}, получен type={actual_type}, intent={actual_intent_from_result}")
        
        # Проверка is_new_query / is_clarification
        if 'is_new_query' in expected:
            # Используем сохраненное значение из анализа, если есть
            actual_is_new = step_result.get('_is_new_query', None)
            if actual_is_new is not None:
                if expected['is_new_query'] == actual_is_new:
                    checks["passed"].append(f"is_new_query корректен: {actual_is_new}")
                else:
                    checks["failed"].append(f"is_new_query неверен: ожидался {expected['is_new_query']}, получен {actual_is_new}")
            else:
                # Если нет сохраненного значения, проверяем через другие признаки
                checks["warnings"].append("Проверка is_new_query: значение не найдено в результате")
        
        if 'is_clarification' in expected:
            actual_type = step_result.get('type', '')
            # Уточнение обычно приводит к needs_clarification, ready_for_search или extracted_fields
            is_clarification = actual_type in ['needs_clarification', 'ready_for_search', 'needs_user_clarification'] or \
                              'extracted_fields' in step_result
            if expected['is_clarification'] == is_clarification:
                checks["passed"].append(f"is_clarification корректен: {is_clarification}")
            else:
                checks["warnings"].append(f"is_clarification: ожидался {expected['is_clarification']}, получен {is_clarification} (type={actual_type})")
        
        # Проверка confidence
        # Confidence может быть в разных местах в зависимости от типа результата
        actual_confidence = step_result.get('confidence', None)
        if actual_confidence is None:
            # Пытаемся найти confidence в других местах
            # Приоритет: intent_analysis_confidence (для is_new_query) > clarification_confidence > 0.0
            actual_confidence = step_result.get('_intent_analysis_confidence', None) or \
                              step_result.get('_clarification_confidence', None) or 0.0
        
        if 'confidence_min' in expected:
            if actual_confidence >= expected['confidence_min']:
                checks["passed"].append(f"Confidence достаточен: {actual_confidence:.2f} >= {expected['confidence_min']}")
            else:
                checks["failed"].append(f"Confidence недостаточен: {actual_confidence:.2f} < {expected['confidence_min']}")
        
        if 'confidence_range' in expected:
            min_conf, max_conf = expected['confidence_range']
            if min_conf <= actual_confidence <= max_conf:
                checks["passed"].append(f"Confidence в диапазоне: {actual_confidence:.2f} в [{min_conf}, {max_conf}]")
            else:
                checks["warnings"].append(f"Confidence вне диапазона: {actual_confidence:.2f}, ожидался [{min_conf}, {max_conf}]")
        
        # Проверка should_ask_question
        if 'should_ask_question' in expected:
            # Вопрос может быть в разных форматах
            # Проверяем наличие вопроса: либо есть поле question с непустым значением, либо тип результата указывает на необходимость уточнения
            question_value = step_result.get('question', '')
            has_question_field = bool(question_value and len(str(question_value).strip()) > 0)
            result_type = step_result.get('type', '')
            has_clarification_type = result_type in ['needs_user_clarification', 'needs_clarification', 'characteristics_confirmation']
            has_question = has_question_field or has_clarification_type
            
            if expected['should_ask_question'] == has_question:
                checks["passed"].append(f"Вопрос задан корректно: {has_question}")
            else:
                question_preview = str(question_value)[:50] + '...' if len(str(question_value)) > 50 else str(question_value)
                checks["failed"].append(f"Вопрос: ожидался {expected['should_ask_question']}, получен {has_question} (type={result_type}, has_question_field={has_question_field}, has_clarification_type={has_clarification_type}, question='{question_preview}')")
        
        # Проверка контекста (упрощенная)
        if 'context_after' in expected:
            # Получаем контекст из результата (если есть) или из сохраненного _actual_context
            actual_context = step_result.get('extracted_fields', {}) or \
                           step_result.get('context', {}) or \
                           step_result.get('_actual_context', {})
            
            expected_context = expected['context_after']
            
            context_checks = []
            
            # Функция нормализации текста для сравнения (ё -> е, убираем лишние пробелы)
            def normalize_text(text):
                if not text:
                    return ""
                text = str(text).lower().strip()
                # Заменяем ё на е для сравнения
                text = text.replace('ё', 'е').replace('Ё', 'е')
                return text
            
            for key, expected_value in expected_context.items():
                actual_value = actual_context.get(key, '')
                expected_normalized = normalize_text(expected_value)
                actual_normalized = normalize_text(actual_value)
                
                # Для полей exclude_* проверяем, что все значения из ожидаемого присутствуют в фактическом
                # (для поддержки накопления исключений, например "белый, красный")
                if key.startswith('exclude_'):
                    # Разбиваем на отдельные значения (по запятой)
                    expected_values = [v.strip() for v in expected_normalized.split(',') if v.strip()]
                    actual_values = [v.strip() for v in actual_normalized.split(',') if v.strip()]
                    
                    # Проверяем, что все ожидаемые значения присутствуют в фактических
                    all_found = all(
                        any(exp_val in act_val or act_val in exp_val or exp_val == act_val 
                            for act_val in actual_values)
                        for exp_val in expected_values
                    )
                    
                    if all_found and expected_values:
                        context_checks.append(f"✓ {key}: '{actual_value}' (ожидалось '{expected_value}')")
                    elif expected_normalized == actual_normalized:
                        context_checks.append(f"✓ {key}: '{actual_value}' (ожидалось '{expected_value}')")
                    else:
                        context_checks.append(f"✗ {key}: ожидался '{expected_value}', получен '{actual_value}'")
                else:
                    # Обычные поля - проверка как раньше
                    # Более гибкая проверка: содержится ли ожидаемое значение в фактическом или наоборот
                    # или они совпадают
                    if expected_normalized == actual_normalized or \
                       expected_normalized in actual_normalized or \
                       actual_normalized in expected_normalized or \
                       (expected_normalized and actual_normalized and len(set(expected_normalized.split()) & set(actual_normalized.split())) > 0):
                        context_checks.append(f"✓ {key}: '{actual_value}' (ожидалось '{expected_value}')")
                    else:
                        context_checks.append(f"✗ {key}: ожидался '{expected_value}', получен '{actual_value}'")
            
            # Разделяем на пройденные и не пройденные
            passed_checks = [c for c in context_checks if '✓' in c]
            failed_checks = [c for c in context_checks if '✗' in c]
            
            checks["passed"].extend(passed_checks)
            if failed_checks:
                checks["failed"].extend(failed_checks)
        
        # Проверка should_clear
        if 'should_clear' in expected:
            # Это сложно проверить без доступа к внутреннему состоянию
            # Проверяем через наличие полей в контексте
            if expected['should_clear']:
                checks["warnings"].append("Проверка should_clear требует ручной проверки")
            else:
                checks["warnings"].append("Проверка should_clear требует ручной проверки")
        
        return checks
    
    async def run_scenario(self, scenario: Dict[str, Any]) -> Dict[str, Any]:
        """Запустить один сценарий"""
        scenario_id = scenario.get('id', 'unknown')
        category = scenario.get('category', 'unknown')
        description = scenario.get('description', '')
        dialog = scenario.get('dialog', [])
        expected = scenario.get('expected', [])
        
        self._log(f"\n{'='*80}")
        self._log(f"[ТЕСТ] {scenario_id}: {description}")
        self._log(f"Категория: {category}")
        self._log(f"{'='*80}")
        
        # Очищаем контекст перед тестом
        self.tester.context.clear()
        self.tester.context.pending_clarification = None
        
        step_results = []
        step_checks = []
        
        for step_num, message in enumerate(dialog, 1):
            print(f"\n{'─'*80}")
            print(f"Шаг {step_num}/{len(dialog)}: '{message}'")
            print(f"{'─'*80}")
            
            try:
                result = await self.tester.process_message(message)
                
                # Добавляем актуальный контекст из тестера для проверок
                result['_actual_context'] = self.tester.context.extracted_fields.copy()
                result['_pending_clarification'] = self.tester.context.pending_clarification is not None
                
                # Сохраняем confidence из анализа уточнений и нового запроса, если есть
                if hasattr(self.tester, 'last_clarification_confidence'):
                    result['_clarification_confidence'] = self.tester.last_clarification_confidence
                if hasattr(self.tester, 'last_intent_analysis_confidence'):
                    result['_intent_analysis_confidence'] = self.tester.last_intent_analysis_confidence
                    result['_is_new_query'] = self.tester.last_is_new_query
                
                step_results.append(result)
                
                # Проверяем ожидания для этого шага
                # Используем ожидания по порядку, если номер шага совпадает или не указан
                if step_num <= len(expected):
                    step_expected = expected[step_num - 1]
                    # Проверяем по номеру шага или просто берем по порядку
                    expected_step_num = step_expected.get('step', step_num)
                    # Если номер шага совпадает или не указан - проверяем
                    if expected_step_num == step_num or step_expected.get('step') is None:
                        checks = self.check_expectation(result, step_expected, step_num)
                        step_checks.append(checks)
                    else:
                        step_checks.append({"passed": [], "failed": [], "warnings": [f"Ожидания для шага {expected_step_num}, текущий шаг {step_num} - пропуск"]})
                else:
                    # Если шагов больше, чем ожиданий - не проверяем строго
                    step_checks.append({"passed": [], "failed": [], "warnings": ["Нет ожиданий для этого шага"]})
                
                # Небольшая задержка между шагами
                await asyncio.sleep(0.5)
            
            except Exception as e:
                error_msg = f"[ОШИБКА] Ошибка на шаге {step_num}: {e}"
                self._log(error_msg)
                import traceback
                traceback_str = traceback.format_exc()
                self._log(traceback_str)
                step_results.append({"error": str(e)})
                step_checks.append({"passed": [], "failed": [f"Ошибка: {e}"], "warnings": []})
        
        # Подсчитываем результаты
        total_passed = sum(len(checks['passed']) for checks in step_checks)
        total_failed = sum(len(checks['failed']) for checks in step_checks)
        total_warnings = sum(len(checks['warnings']) for checks in step_checks)
        
        # Определяем статус теста
        if total_failed == 0 and total_warnings == 0:
            status = "[PASSED] ПРОЙДЕН"
        elif total_failed == 0:
            status = "[PASSED WITH WARNINGS] ПРОЙДЕН С ПРЕДУПРЕЖДЕНИЯМИ"
        else:
            status = "[FAILED] ПРОВАЛЕН"
        
        self._log(f"\n{'='*80}")
        self._log(f"{status}")
        self._log(f"[OK] Пройдено проверок: {total_passed}")
        if total_failed > 0:
            self._log(f"[FAIL] Не пройдено: {total_failed}")
        if total_warnings > 0:
            self._log(f"[ПРЕДУПРЕЖДЕНИЕ] Предупреждений: {total_warnings}")
        self._log(f"{'='*80}")
        
        result = {
            "scenario_id": scenario_id,
            "category": category,
            "description": description,
            "status": status,
            "total_checks": total_passed + total_failed + total_warnings,
            "total_passed": total_passed,
            "total_failed": total_failed,
            "total_warnings": total_warnings,
            "step_results": step_results,
            "step_checks": step_checks,
            "timestamp": datetime.now().isoformat()
        }
        
        return result
    
    async def run_all(self, category: Optional[str] = None, scenario_id: Optional[str] = None):
        """Запустить все тесты"""
        scenarios = self.filter_scenarios(category, scenario_id)
        
        if not scenarios:
            self._log(f"[ОШИБКА] Не найдено сценариев для запуска")
            if category:
                self._log(f"   Категория: {category}")
            if scenario_id:
                self._log(f"   ID сценария: {scenario_id}")
                # Предлагаем доступные файлы и ID сценариев
                script_dir = Path(__file__).parent
                available_files = list(script_dir.glob('*_scenarios.json')) + list(script_dir.glob('test_scenarios.json'))
                if available_files:
                    self._log(f"   Доступные файлы со сценариями:")
                    for f in available_files:
                        try:
                            with open(f, 'r', encoding='utf-8') as file:
                                data = json.load(file)
                                file_scenarios = data.get('scenarios', [])
                                file_ids = [s.get('id', 'N/A') for s in file_scenarios]
                                if scenario_id in file_ids:
                                    self._log(f"     ✓ {f.name} (содержит сценарий '{scenario_id}')")
                                else:
                                    self._log(f"     - {f.name} ({len(file_scenarios)} сценариев)")
                        except:
                            self._log(f"     - {f.name} (ошибка чтения)")
                    self._log(f"   Попробуйте: python batch_test_scenarios.py --file <имя_файла> --scenario {scenario_id}")
            return
        
        self._log(f"\n{'='*80}")
        self._log(f"ЗАПУСК ПАКЕТНОГО ТЕСТИРОВАНИЯ")
        self._log(f"{'='*80}")
        self._log(f"Количество сценариев: {len(scenarios)}")
        if category:
            print(f"Категория: {category}")
        if scenario_id:
            print(f"ID сценария: {scenario_id}")
        print(f"{'='*80}\n")
        
        for scenario in scenarios:
            result = await self.run_scenario(scenario)
            self.results.append(result)
        
        # Выводим итоговую статистику
        self.print_summary()
    
    def _log(self, message: str):
        """Логировать сообщение (в консоль и в буфер)"""
        print(message)
        if self.log_file:
            self.log_buffer.append(message)
    
    def print_summary(self):
        """Вывести итоговую статистику"""
        self._log(f"\n{'='*80}")
        self._log(f"[СТАТИСТИКА] ИТОГОВАЯ СТАТИСТИКА")
        self._log(f"{'='*80}")
        
        total = len(self.results)
        passed = len([r for r in self.results if "PASSED" in r['status']])
        failed = len([r for r in self.results if "FAILED" in r['status']])
        warnings_only = len([r for r in self.results if "WARNINGS" in r['status']])
        
        self._log(f"Всего тестов: {total}")
        self._log(f"[УСПЕШНО] Успешно: {passed} ({passed/total*100:.1f}%)")
        self._log(f"[ПРЕДУПРЕЖДЕНИЕ] С предупреждениями: {warnings_only}")
        self._log(f"[ПРОВАЛЕНО] Провалено: {failed} ({failed/total*100:.1f}%)")
        
        if failed > 0:
            self._log(f"\n[ПРОВАЛЕНО] Проваленные тесты:")
            for result in self.results:
                if "FAILED" in result['status']:
                    self._log(f"  - {result['scenario_id']}: {result['description']}")
        
        self._log(f"{'='*80}")
        
        # Сохраняем лог в файл, если указан
        if self.log_file and self.log_buffer:
            self.save_log()
    
    def save_log(self):
        """Сохранить текстовый лог в файл с UTF-8"""
        try:
            with open(self.log_file, 'w', encoding='utf-8') as f:
                f.write('\n'.join(self.log_buffer))
            print(f"\n[СОХРАНЕНО] Текстовый лог сохранен: {self.log_file}")
        except Exception as e:
            print(f"\n[ОШИБКА] Не удалось сохранить лог: {e}")
    
    def save_report(self, output_file: str):
        """Сохранить отчет в файл"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "total_tests": len(self.results),
            "passed": len([r for r in self.results if "PASSED" in r['status']]),
            "failed": len([r for r in self.results if "FAILED" in r['status']]),
            "results": self.results
        }
        
        output_path = Path(output_file)
        if not output_path.is_absolute():
            output_path = Path.cwd() / output_path
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        print(f"\n[СОХРАНЕНО] Отчет сохранен: {output_path}")
    
    def save_single_scenario_report(self, scenario_id: str, output_file: str):
        """Сохранить детальный отчет одного сценария"""
        # Находим результат сценария
        scenario_result = None
        for result in self.results:
            if result.get('scenario_id') == scenario_id:
                scenario_result = result
                break
        
        if not scenario_result:
            print(f"[ОШИБКА] Сценарий '{scenario_id}' не найден в результатах")
            return
        
        # Формируем детальный отчет
        detailed_report = {
            "timestamp": datetime.now().isoformat(),
            "scenario_id": scenario_result.get('scenario_id'),
            "description": scenario_result.get('description'),
            "category": scenario_result.get('category'),
            "status": scenario_result.get('status'),
            "statistics": {
                "total_checks": scenario_result.get('total_checks', 0),
                "total_passed": scenario_result.get('total_passed', 0),
                "total_failed": scenario_result.get('total_failed', 0),
                "total_warnings": scenario_result.get('total_warnings', 0)
            },
            "steps": []
        }
        
        # Добавляем детальную информацию по каждому шагу
        step_results = scenario_result.get('step_results', [])
        step_checks = scenario_result.get('step_checks', [])
        
        for step_idx in range(max(len(step_results), len(step_checks))):
            step_info = {
                "step_number": step_idx + 1,
                "checks": {
                    "passed": step_checks[step_idx].get('passed', []) if step_idx < len(step_checks) else [],
                    "failed": step_checks[step_idx].get('failed', []) if step_idx < len(step_checks) else [],
                    "warnings": step_checks[step_idx].get('warnings', []) if step_idx < len(step_checks) else []
                }
            }
            
            # Добавляем результат шага, если есть
            if step_idx < len(step_results):
                step_result = step_results[step_idx]
                step_info["result"] = {
                    "type": step_result.get('type'),
                    "intent": step_result.get('intent'),
                    "message": step_result.get('message', '')[:200] if step_result.get('message') else None,
                    "question": step_result.get('question', '')[:200] if step_result.get('question') else None,
                    "extracted_fields": step_result.get('extracted_fields', {}),
                    "context": step_result.get('context', {}),
                    "confidence": step_result.get('confidence'),
                    "_actual_context": step_result.get('_actual_context', {})
                }
            
            detailed_report["steps"].append(step_info)
        
        # Сохраняем в файл
        output_path = Path(output_file)
        if not output_path.is_absolute():
            output_path = Path.cwd() / output_path
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(detailed_report, f, ensure_ascii=False, indent=2)
        
        print(f"\n[ОТЧЕТ] Детальный отчет сценария '{scenario_id}' сохранен: {output_path}")
        print(f"  Статус: {scenario_result.get('status')}")
        print(f"  Проверок: {scenario_result.get('total_checks', 0)}")
        print(f"  Успешно: {scenario_result.get('total_passed', 0)}")
        print(f"  Провалено: {scenario_result.get('total_failed', 0)}")
        
        # Также создаем текстовую версию отчета
        text_output_path = output_path.with_suffix('.txt')
        with open(text_output_path, 'w', encoding='utf-8') as f:
            f.write(f"ДЕТАЛЬНЫЙ ОТЧЕТ ПО СЦЕНАРИЮ: {scenario_id}\n")
            f.write(f"{'='*80}\n")
            f.write(f"Описание: {detailed_report['description']}\n")
            f.write(f"Категория: {detailed_report['category']}\n")
            f.write(f"Статус: {detailed_report['status']}\n")
            f.write(f"Время: {detailed_report['timestamp']}\n")
            f.write(f"\n{'='*80}\n")
            f.write(f"СТАТИСТИКА\n")
            f.write(f"{'='*80}\n")
            f.write(f"Всего проверок: {detailed_report['statistics']['total_checks']}\n")
            f.write(f"Успешно: {detailed_report['statistics']['total_passed']}\n")
            f.write(f"Провалено: {detailed_report['statistics']['total_failed']}\n")
            f.write(f"Предупреждения: {detailed_report['statistics']['total_warnings']}\n")
            f.write(f"\n{'='*80}\n")
            f.write(f"ДЕТАЛИ ПО ШАГАМ\n")
            f.write(f"{'='*80}\n\n")
            
            for step in detailed_report['steps']:
                f.write(f"ШАГ {step['step_number']}\n")
                f.write(f"{'-'*80}\n")
                
                if 'result' in step:
                    f.write(f"Результат:\n")
                    f.write(f"  Тип: {step['result'].get('type', 'N/A')}\n")
                    f.write(f"  Intent: {step['result'].get('intent', 'N/A')}\n")
                    if step['result'].get('message'):
                        f.write(f"  Сообщение: {step['result']['message']}\n")
                    if step['result'].get('question'):
                        f.write(f"  Вопрос: {step['result']['question']}\n")
                    if step['result'].get('extracted_fields'):
                        f.write(f"  Извлеченные поля: {json.dumps(step['result']['extracted_fields'], ensure_ascii=False, indent=4)}\n")
                    if step['result'].get('_actual_context'):
                        f.write(f"  Контекст после шага: {json.dumps(step['result']['_actual_context'], ensure_ascii=False, indent=4)}\n")
                
                f.write(f"\nПроверки:\n")
                if step['checks'].get('passed'):
                    f.write(f"  УСПЕШНО:\n")
                    for check in step['checks']['passed']:
                        f.write(f"    ✓ {check}\n")
                if step['checks'].get('failed'):
                    f.write(f"  ПРОВАЛЕНО:\n")
                    for check in step['checks']['failed']:
                        f.write(f"    ✗ {check}\n")
                if step['checks'].get('warnings'):
                    f.write(f"  ПРЕДУПРЕЖДЕНИЯ:\n")
                    for check in step['checks']['warnings']:
                        f.write(f"    ⚠ {check}\n")
                
                f.write(f"\n")
        
        print(f"[ОТЧЕТ] Текстовая версия отчета сохранена: {text_output_path}")


async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(
        description="Пакетное тестирование сценариев диалогового извлечения",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:
  # Все сценарии из test_scenarios.json
  python batch_test_scenarios.py

  # Сценарии из другого файла
  python batch_test_scenarios.py --file advanced_test_scenarios.json

  # Конкретная категория
  python batch_test_scenarios.py --category "Сложные"

  # Конкретный сценарий
  python batch_test_scenarios.py --scenario "A1"

  # С сохранением отчета
  python batch_test_scenarios.py --file advanced_test_scenarios.json --output report.json
  
  # Запуск одного сценария с детальным выводом в файл
  python batch_test_scenarios.py --scenario "C1" --single-output results/c1_report.json
  
  # Запуск одного сценария с логом и детальным отчетом
  python batch_test_scenarios.py --scenario "C2" --log results/c2.log --single-output results/c2_report.json
        """
    )
    parser.add_argument(
        '--file', '-f',
        type=str,
        default=None,
        help='Файл со сценариями (по умолчанию: test_scenarios.json). Может быть относительным или абсолютным путем.'
    )
    parser.add_argument(
        '--category', '-c',
        type=str,
        help='Фильтр по категории тестов'
    )
    parser.add_argument(
        '--scenario', '-s',
        type=str,
        help='ID конкретного сценария (например, "1.1")'
    )
    parser.add_argument(
        '--output', '-o',
        type=str,
        help='Файл для сохранения отчета (JSON)'
    )
    parser.add_argument(
        '--log', '-l',
        type=str,
        help='Файл для сохранения текстового лога (UTF-8)'
    )
    parser.add_argument(
        '--single-output', '--so',
        type=str,
        help='Файл для сохранения детального отчета одного сценария (используется с --scenario)'
    )
    parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='Минимальный вывод (только статистика)'
    )
    
    args = parser.parse_args()
    
    tester = ScenarioTester(scenarios_file=args.file, log_file=args.log)
    
    # Запускаем тесты
    await tester.run_all(
        category=args.category,
        scenario_id=args.scenario
    )
    
    # Сохраняем отчет, если указан
    if args.output:
        tester.save_report(args.output)
    
    # Если указан single-output и scenario - сохраняем детальный отчет одного сценария
    if args.single_output and args.scenario:
        tester.save_single_scenario_report(args.scenario, args.single_output)


if __name__ == "__main__":
    asyncio.run(main())

