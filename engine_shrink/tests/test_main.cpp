#include <iostream>

void run_test_csv_loader();
void run_test_shrink_detector();
void run_test_segment_tree();
void run_test_json_writer();
void run_test_brand_ranker();
void run_test_value_scorer();

int main() {
  std::cout << "Running tests..." << std::endl;
  run_test_csv_loader();
  run_test_shrink_detector();
  run_test_segment_tree();
  run_test_json_writer();
  run_test_brand_ranker();
  run_test_value_scorer();
  return 0;
}
