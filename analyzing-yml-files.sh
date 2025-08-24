#!/bin/bash

# analyzing-yml-files.sh -- Summarise LLVM optimisation-remark YAML that has
# already been bucketed by parsing-yml-files.sh.
#
# Usage:
#   analyzing-yml-files.sh [analyzing-*.txt files]
#     If no files are supplied, the script analyses every analyzing-*.txt file
#     found in the current directory.

# Count number of passes
declare -i passes=0
# Count number of fails
declare -i fails=0
# Dictionary: Reasons for fails -> fails
declare -A fail_reasons

if [ "$#" -gt 0 ]; then
  files=("$@")
else
  files=(analyzing-*.txt)
fi

for file in "${files[@]}"; do
    # Count !Missed documents and reasons
    missed_names=$(yq eval-all 'select(tag == "!Missed") |.Name' "$file" | grep -v '^---')
    
    while IFS= read -r reason; do
        if [[ -n "$reason" ]]; then
            ((fail_reasons["$reason"]++))
        fi
    done <<< "$missed_names"
    
    # Count number of passes
    file_passed_count=$(yq eval-all 'select(tag == "!Passed")' "$file" | grep '^---' | wc -l)
    passes=$((passes + file_passed_count))
    
    # Count number of fails
    file_failed_count=$(yq eval-all 'select(tag == "!Missed")' "$file" | grep '^---' | wc -l)
    fails=$((fails + file_failed_count))

    echo "Processed $file"
    echo "  Passed documents: $file_passed_count"
    echo "  Missed documents: $file_failed_count"
    echo
done

echo "======================== Summary ========================"
echo "Passes: $passes"
echo "Fails:  $fails"
echo "Fail reasons:" 

for key in "${!fail_reasons[@]}"; do
    echo "${key}, ${fail_reasons[$key]}"
done