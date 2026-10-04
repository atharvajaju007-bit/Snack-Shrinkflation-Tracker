import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from import_off_csv import normalize_brand, map_category, get_canonical

def test_aliases():
    assert normalize_brand("thumps up", "", "some drink") == "Thums Up"
    assert normalize_brand("coca cola company", "", "drink") == "Coca-Cola"
    assert normalize_brand("balaji wafers", "", "namkeen") == "Balaji"
    assert normalize_brand("britannia digestive", "", "biscuit") == "Britannia"
    assert normalize_brand("aquafina is sold by pepsico", "", "water") == "Aquafina"
    assert normalize_brand("hershey s", "", "chocolate") == "Hershey's"
    assert normalize_brand("kellogg's", "", "cereal") == "Kellogg's"
    assert normalize_brand("lay's", "", "chips") == "Lay's"
    assert normalize_brand("haldirams", "", "namkeen") == "Haldiram's"
    assert normalize_brand("too yum", "", "snack") == "Too Yumm"
    assert normalize_brand("yogabar", "", "bar") == "Yoga Bar"
    assert normalize_brand("thewholetruth", "", "bar") == "The Whole Truth"
    assert normalize_brand("optimumnutrition", "", "whey") == "Optimum Nutrition"
    
def test_categories():
    # chips-tagged row with salty-snacks tag goes to chips
    assert map_category("potato crisps", "en:salty-snacks,en:potato-crisps", get_canonical("Lay's")) == "chips"
    
    # row with only en:salty-snacks goes nowhere (unmapped)
    assert map_category("random snack", "en:salty-snacks", get_canonical("Random")) == "unmapped"
    
    # dairy-tagged row that also has en:chips-and-crisps is excluded from dairy
    assert map_category("cheese chip", "en:dairies,en:chips-and-crisps", get_canonical("Random")) == "chips"

if __name__ == "__main__":
    test_aliases()
    test_categories()
    print("All tests passed!")
