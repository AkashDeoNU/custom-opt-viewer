#!/bin/bash

# analyzing-yml-files.sh -- Summarise LLVM optimisation-remark YAML that has
# already been bucketed by parsing-yml-files.sh.
#
# Usage:
#   analyzing-yml-files.sh [analyzing-*.txt files]
#     If no files are supplied, the script analyses every analyzing-*.txt file
#     found in the current directory.

# Associative arrays to track stats by pass type
declare -A pass_type_passes
declare -A pass_type_fails
declare -A pass_type_reasons

if [ "$#" -gt 0 ]; then
  files=("$@")
else
  files=(analyzing-*.txt)
fi

for file in "${files[@]}"; do
    # Determine pass type from filename
    if [[ "$file" == *"slp-vectorizer"* ]]; then
        pass_type="SLP Vectorizer"
    elif [[ "$file" == *"loop-vectorize"* ]]; then
        pass_type="Loop Vectorizer"
    elif [[ "$file" == *"misc"* ]]; then
        pass_type="Misc Vectorizers"
    else
        pass_type="Unknown"
    fi
    
    # Count !Missed documents and reasons
    missed_names=$(yq eval-all 'select(tag == "!Missed") |.Name' "$file" | grep -v '^---')
    
    while IFS= read -r reason; do
        if [[ -n "$reason" ]]; then
            ((pass_type_reasons["$pass_type:$reason"]++))
        fi
    done <<< "$missed_names"
    
    # Count number of passes and fails for this pass type
    file_passed_count=$(yq eval-all 'select(tag == "!Passed")' "$file" | grep '^---' | wc -l)
    file_failed_count=$(yq eval-all 'select(tag == "!Missed")' "$file" | grep '^---' | wc -l)
    
    pass_type_passes["$pass_type"]=$((${pass_type_passes["$pass_type"]:-0} + file_passed_count))
    pass_type_fails["$pass_type"]=$((${pass_type_fails["$pass_type"]:-0} + file_failed_count))

    echo "Processed $file -> $pass_type"
done

echo
echo "======================== Results by Pass Type ========================"

# Display results for each pass type
for pass_type in "${!pass_type_passes[@]}"; do
    echo
    echo "--- $pass_type ---"
    echo "  Passes: ${pass_type_passes[$pass_type]}"
    echo "  Fails:  ${pass_type_fails[$pass_type]}"
    echo "  Fail reasons:"
    
    # Show fail reasons for this pass type
    has_reasons=false
    for key in "${!pass_type_reasons[@]}"; do
        if [[ "$key" == "$pass_type:"* ]]; then
            reason="${key#$pass_type:}"
            echo "    $reason: ${pass_type_reasons[$key]}"
            has_reasons=true
        fi
    done
    
    if [[ "$has_reasons" == false ]]; then
        echo "    (no failures)"
    fi
done

# Overall summary
total_passes=0
total_fails=0
for count in "${pass_type_passes[@]}"; do
    total_passes=$((total_passes + count))
done
for count in "${pass_type_fails[@]}"; do
    total_fails=$((total_fails + count))
done

echo
echo "======================== Overall Summary ========================"
echo "Total Passes: $total_passes"
echo "Total Fails:  $total_fails"
