import json
from datetime import datetime
from pathlib import Path
import csv
import re
import numpy as np
from typing import List, Dict, Tuple

output_path = ''
extracted_path = ''
ground_truth_path = ''
prompt_number = 2
description = ""

performance_csv = ''

class EvaluationConfig:
    """Configuration for evaluation parameters"""
    def __init__(self):
        self.temperature_tolerance = 0  # Kelvin
        self.numeric_tolerance = 0   # Relative difference
        self.unit_mappings = {
            "weight_concentration": {
                "wt%": 1,
                "%w/v": 1,
                "mg/mL": 1  # conversion factor to standard unit
            }
        }
        self.temperature_mappings = {
            "room temperature": "296 K",
            "room temp": "296 K",
            "room temp.": "296 K",
            "RT": "296 K",
            "r.t.": "296 K",
            "22 °C": "295 K"
        }

class ComparisonResult:
    """Detailed comparison results"""
    def __init__(self):
        self.true_positives = []
        self.false_positives = []
        self.true_negatives = []
        self.false_negatives = []
        self.errors = []
        
    def add_error(self, path: str, pred_value: any, true_value: any):
        self.errors.append({
            "path": path,
            "predicted": pred_value,
            "truth": true_value
        })

def load_json(filepath):
    with open(filepath, 'r') as file:
        return json.load(file)

def flatten_json(json_obj, parent_key='', sep='_', depth=0):
    """Flattens nested JSON structure into key-value pairs"""
    if depth > 5:  # Maximum expected nesting depth
        return {parent_key: str(json_obj)}
    
    items = []
    for k, v in json_obj.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_json(v, new_key, sep=sep, depth=depth+1).items())
        elif isinstance(v, list):
            # Special handling for empty lists
            if not v:
                items.append((new_key, []))
            else:
                for i, item in enumerate(v):
                    if isinstance(item, dict):
                        items.extend(flatten_json(item, f"{new_key}_{i}", sep=sep, depth=depth+1).items())
                    else:
                        items.append((f"{new_key}_{i}", item))
        else:
            items.append((new_key, v))
    return dict(items)

def match_items(pred_items, true_items):
    """Matches corresponding items in lists within JSON"""
    matches = []
    used_true_indices = set()
    
    for i, pred_item in enumerate(pred_items):
        best_match_score = -1
        best_match_idx = -1
        
        for j, true_item in enumerate(true_items):
            if j in used_true_indices:
                continue
                
            # Count matching properties
            match_score = sum(1 for k, v in pred_item.items() 
                            if k in true_item and true_item[k] == v)
            
            if match_score > best_match_score:
                best_match_score = match_score
                best_match_idx = j
        
        if best_match_score > 0:
            matches.append((i, best_match_idx))
            used_true_indices.add(best_match_idx)
    
    return matches

def reorder_lists(extracted, ground_truth):
    """Reorder lists in the data to align matching items"""
    if not isinstance(extracted, dict) or not isinstance(ground_truth, dict):
        return extracted, ground_truth
    
    result_extracted = {}
    result_ground_truth = {}
    
    for key in extracted:
        if isinstance(extracted[key], list) and key in ground_truth:
            if all(isinstance(item, dict) for item in extracted[key]) and \
               all(isinstance(item, dict) for item in ground_truth[key]):
                # Match and reorder list items
                matches = match_items(extracted[key], ground_truth[key])
                
                # Create new lists with matched items
                new_extracted = []
                new_ground_truth = []
                
                for pred_idx, true_idx in matches:
                    new_extracted.append(extracted[key][pred_idx])
                    new_ground_truth.append(ground_truth[key][true_idx])
                
                # Add unmatched items
                used_pred = {i for i, _ in matches}
                used_true = {j for _, j in matches}
                
                for i, item in enumerate(extracted[key]):
                    if i not in used_pred:
                        new_extracted.append(item)
                
                for j, item in enumerate(ground_truth[key]):
                    if j not in used_true:
                        new_ground_truth.append(item)
                
                result_extracted[key] = new_extracted
                result_ground_truth[key] = new_ground_truth
            else:
                result_extracted[key] = extracted[key]
                result_ground_truth[key] = ground_truth[key]
        else:
            result_extracted[key] = extracted[key]
            result_ground_truth[key] = ground_truth[key]
    
    return result_extracted, result_ground_truth

def normalize_value(value):
    """Normalize value by removing extra whitespace if it's a string"""
    if isinstance(value, str):
        # Remove all whitespace between alphanumeric or special characters
        return ''.join(value.split())
    elif isinstance(value, list):
        # Properly handle lists, including empty lists
        return value
    return value

def compare_numeric_values(pred: float, true: float, tolerance: float) -> bool:
    """Compare numeric values within relative tolerance"""
    if pred is None or true is None:
        return pred == true
    return abs(pred - true) <= tolerance * abs(true)

# add temperature comparison logic: convert to Kelvin and compare
def parse_temperature(temp_str: str) -> tuple[float, str]:
    """Parse temperature string into value and unit"""
    if isinstance(temp_str, (int, float)):
        return float(temp_str), 'K'
        
    # Remove spaces between number and unit
    temp_str = ''.join(temp_str.split())
    
    # Match patterns like "295K", "22°C", "22C"
    match = re.match(r'^(-?\d+\.?\d*)(°?[CK])$', temp_str)
    if match:
        value = float(match.group(1))
        unit = match.group(2).replace('°', '')
        return value, unit
    
    return None, None

def convert_to_kelvin(value: float, unit: str) -> float:
    """Convert temperature to Kelvin"""
    if unit == 'K':
        return value
    elif unit == 'C':
        return value + 273.15
    return None

def normalize_temp_text(temp_str: str, mappings: dict) -> str:
    """Normalize temperature text to standard form"""
    if not isinstance(temp_str, str):
        return temp_str
    
    # Remove spaces and convert to lowercase for consistent comparison
    normalized = temp_str.lower().replace(' ', '')
    
    # Convert to standardized form if it's a text temperature
    for key, value in mappings.items():
        if normalized == key.lower().replace(' ', ''):
            return value
    return temp_str

def compare_temperatures(pred: str, true: str, config: EvaluationConfig) -> tuple[bool, float, float]:
    """Compare temperature values with mapping and tolerance"""
    # Handle null values
    if pred is None or true is None:
        return (pred == true), None, None
    
    # First normalize any text temperatures to their Kelvin form
    pred = normalize_temp_text(pred, config.temperature_mappings)
    true = normalize_temp_text(true, config.temperature_mappings)
    
    # Parse temperatures
    pred_value, pred_unit = parse_temperature(pred)
    true_value, true_unit = parse_temperature(true)
    
    if pred_value is None or true_value is None:
        # If parsing failed, do exact string comparison
        return (pred == true), None, None
    
    # Convert to Kelvin
    pred_kelvin = convert_to_kelvin(pred_value, pred_unit)
    true_kelvin = convert_to_kelvin(true_value, true_unit)
    
    if pred_kelvin is None or true_kelvin is None:
        return False, None, None
    
    # Compare within tolerance
    is_match = abs(pred_kelvin - true_kelvin) <= config.temperature_tolerance
    
    return is_match, pred_kelvin, true_kelvin

def compare_lists(pred_list: list, true_list: list, key: str, result: ComparisonResult) -> None:
    """Compare lists element by element and update result accordingly"""
    # If both lists are empty, count as true negative
    if not pred_list and not true_list:
        result.true_negatives.append(key)
        return
        
    # For all other cases, we only compare the elements
    # Don't classify the list itself if at least one list has elements
    max_length = max(len(pred_list), len(true_list))
    
    # Compare items at each index
    for i in range(max_length):
        item_key = f"{key}_{i}"
        pred_item = pred_list[i] if i < len(pred_list) else None
        true_item = true_list[i] if i < len(true_list) else None
        
        # Use same logic as in compare_json for regular values
        if true_item is None and pred_item is None:
            result.true_negatives.append(item_key)
        elif true_item == pred_item:
            result.true_positives.append(item_key)
        elif true_item is None and pred_item is not None:
            result.false_positives.append(item_key)
            result.add_error(item_key, pred_item, true_item)
        elif true_item is not None and pred_item is None:
            result.false_negatives.append(item_key)
            result.add_error(item_key, pred_item, true_item)
        else:
            result.false_positives.append(item_key)
            result.add_error(item_key, pred_item, true_item)

def compare_json(extracted: dict, ground_truth: dict, config: EvaluationConfig) -> ComparisonResult:
    """Main comparison function"""
    extracted, ground_truth = reorder_lists(extracted, ground_truth)
    extracted_flat = flatten_json(extracted)
    ground_truth_flat = flatten_json(ground_truth)
    
    result = ComparisonResult()
    
    # Get all keys, excluding specific ID patterns
    all_keys = set(extracted_flat.keys()).union(set(ground_truth_flat.keys()))
    all_keys = set(k for k in all_keys
                   if not ((k.startswith('porous_component_') and k.endswith('porous_component_id')) or
                          (k.startswith('porous_liquid_') and k.endswith('pl_id'))))
    
    for key in all_keys:
        pred_value = normalize_value(extracted_flat.get(key))
        true_value = normalize_value(ground_truth_flat.get(key))
        
        # Handle temperature comparisons
        if key.endswith('_temperature') or key.endswith('_temperature_value'):
            is_match, pred_k, true_k = compare_temperatures(pred_value, true_value, config)
            
            # Both null - True Negative
            if pred_value is None and true_value is None:
                result.true_negatives.append(key)
            # Match - True Positive
            elif is_match:
                result.true_positives.append(key)
            # Predicted null but shouldn't be - False Negative
            elif pred_value is None and true_value is not None:
                result.false_negatives.append(key)
                result.add_error(key, "null", f"{true_value} ({true_k}K)")
            # Predicted value but should be null - False Positive
            elif pred_value is not None and true_value is None:
                result.false_positives.append(key)
                result.add_error(key, f"{pred_value} ({pred_k}K)", "null")
            # Values don't match - False Positive
            else:
                result.false_positives.append(key)
                result.add_error(key, f"{pred_value} ({pred_k}K)", f"{true_value} ({true_k}K)")
            continue
            
        # Handle list comparisons
        if isinstance(pred_value, list) or isinstance(true_value, list):
            # Convert non-list values to empty lists for comparison
            pred_list = pred_value if isinstance(pred_value, list) else []
            true_list = true_value if isinstance(true_value, list) else []
            compare_lists(pred_list, true_list, key, result)
            continue
            
        # Case 1: Both values are None/null - True Negative
        if true_value is None and pred_value is None:
            result.true_negatives.append(key)
            
        # Case 2: Values match (excluding empty lists) - True Positive    
        elif true_value == pred_value:
            result.true_positives.append(key)
            
        # Case 3: Prediction exists but should be missing - False Positive
        elif true_value is None and pred_value is not None:
            result.false_positives.append(key)
            result.add_error(key, pred_value, true_value)
            
        # Case 4: Prediction missing but should exist - False Negative
        elif true_value is not None and pred_value is None:
            result.false_negatives.append(key)
            result.add_error(key, pred_value, true_value)
            
        # Case 5: Values don't match - Counted as a False Positive
        else:
            result.false_positives.append(key)
            result.add_error(key, pred_value, true_value)
    
    return result

def print_prompt(prompt_number):
    prompt_path = f'batches/prompts/prompt_{prompt_number}.txt'
    try:
        with open(prompt_path, 'r') as file:
            return file.read()
    except FileNotFoundError:
        return f"Prompt file {prompt_path} not found"

def save_results(precision, recall, f1, accuracy, true_pos, false_pos, true_neg, false_neg, extracted_path, result):
    """Save evaluation results to file, including detailed results from ComparisonResult"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    prompt_content = print_prompt(prompt_number)
    
    # Create directory if it doesn't exist
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # Use UTF-8 encoding when writing the file
    with open(output_path, 'a', encoding='utf-8') as f:
        f.write(f"\nEvaluation Results - {timestamp}\n")
        f.write(f"Prediction file: {extracted_path}\n")
        f.write(f"Ground truth file: {ground_truth_path}\n")
        f.write(f"Description: {description}\n")
        f.write("-" * 50 + "\n")
        f.write("Prompt Content:\n")
        f.write(f"{prompt_content}\n")
        f.write("-" * 50 + "\n")
        f.write("Classification Metrics:\n")
        f.write(f"True Positives: {true_pos}\n")
        f.write(f"False Positives: {false_pos}\n")
        f.write(f"True Negatives: {true_neg}\n")
        f.write(f"False Negatives: {false_neg}\n")
        f.write("\nPerformance Metrics:\n")
        f.write(f"Precision: {precision:.2f}\n")
        f.write(f"Recall: {recall:.2f}\n")
        f.write(f"F1 Score: {f1:.2f}\n")
        f.write(f"Accuracy: {accuracy:.2f}\n")
        f.write("-" * 50 + "\n")
        f.write("\nDetailed Results:\n")
        f.write("\nTrue Positives:\n")
        for tp in result.true_positives:
            f.write(f"  {tp}\n")
        
        f.write("\nFalse Positives:\n")
        for fp in result.false_positives:
            f.write(f"  {fp}\n")
            
        f.write("\nTrue Negatives:\n")
        for tn in result.true_negatives:
            f.write(f"  {tn}\n")
            
        f.write("\nFalse Negatives:\n")
        for fn in result.false_negatives:
            f.write(f"  {fn}\n")
            
        f.write("\nErrors:\n")
        for error in result.errors:
            f.write(f"  {error['path']}: predicted={error['predicted']}, truth={error['truth']}\n")

def extract_version_and_batch(filepath: str) -> tuple:
    """Extract version number, batch info, request number, and choice number from filepath"""
    version_pattern = r'v(\d+)'
    batch_pattern = r'batch(\d+)'
    request_pattern = r'r(\d+)'
    choice_pattern = r'c(\d+)'
    
    version = 'unknown'
    batch = 'unknown'
    request = 'unknown'
    choice = 'unknown'
    
    v_match = re.search(version_pattern, filepath)
    if v_match:
        version = v_match.group(1)
    
    b_match = re.search(batch_pattern, filepath)
    if b_match:
        batch = b_match.group(1)
    
    r_match = re.search(request_pattern, filepath)
    if r_match:
        request = r_match.group(1)
    
    c_match = re.search(choice_pattern, filepath)
    if c_match:
        choice = c_match.group(1)
    
    return version, batch, request, choice

def save_to_csv(extracted_path: str, precision: float, recall: float, f1: float, accuracy: float,
                true_pos: int, false_pos: int, true_neg: int, false_neg: int):
    """Save performance metrics to CSV file for easy plotting"""
    version, batch, request, choice = extract_version_and_batch(extracted_path)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Create directory if it doesn't exist
    Path(performance_csv).parent.mkdir(parents=True, exist_ok=True)
    
    # Check if file exists to write headers
    file_exists = Path(performance_csv).exists()
    
    # Use UTF-8 encoding when writing the CSV
    with open(performance_csv, 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(['Timestamp', 'Version', 'Batch', 'Request', 'Choice', 
                           'True_Positives', 'False_Positives', 'True_Negatives', 'False_Negatives',
                           'Precision', 'Recall', 'F1', 'Accuracy', 'Filepath', 'Ground_Truth_Path'])
        
        writer.writerow([
            timestamp,
            version,
            batch,
            request,
            choice,
            true_pos,
            false_pos,
            true_neg,
            false_neg,
            f"{precision:.4f}",
            f"{recall:.4f}",
            f"{f1:.4f}",
            f"{accuracy:.4f}",
            extracted_path,
            ground_truth_path
        ])

def evaluate_file(extracted_path: str) -> Tuple[Dict, bool]:
    """Evaluate a single file and return metrics"""
    try:
        extracted_data = load_json(extracted_path)
        ground_truth_data = load_json(ground_truth_path)
        
        config = EvaluationConfig()
        result = compare_json(extracted_data, ground_truth_data, config)
        
        precision = len(result.true_positives) / (len(result.true_positives) + len(result.false_positives)) if (len(result.true_positives) + len(result.false_positives)) > 0 else 0
        recall = len(result.true_positives) / (len(result.true_positives) + len(result.false_negatives)) if (len(result.true_positives) + len(result.false_negatives)) > 0 else 0
        f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
        accuracy = len(result.true_positives) / (len(result.true_positives) + len(result.false_positives) + len(result.true_negatives) + len(result.false_negatives)) if (len(result.true_positives) + len(result.false_positives) + len(result.true_negatives) + len(result.false_negatives)) > 0 else 0
        
        metrics = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "accuracy": accuracy,
            "true_pos": len(result.true_positives),
            "false_pos": len(result.false_positives),
            "true_neg": len(result.true_negatives),
            "false_neg": len(result.false_negatives)
        }
        
        save_to_csv(extracted_path, precision, recall, f1, accuracy,
                   len(result.true_positives), len(result.false_positives), len(result.true_negatives), len(result.false_negatives))
        
        save_results(precision, recall, f1, accuracy, len(result.true_positives), len(result.false_positives), len(result.true_negatives), len(result.false_negatives), extracted_path, result)

        return metrics, True
        
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"Error processing {extracted_path}: {str(e)}")
        return None, False

def main():
    print(f"Evaluating {extracted_path}")
    evaluate_file(extracted_path)

if __name__ == "__main__":
    main()
