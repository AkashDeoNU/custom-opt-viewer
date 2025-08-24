#!/bin/bash                                                                                   
> analyzing-loop-vectorize.txt                                                              
> analyzing-slp-vectorizer.txt                                                              
> analyzing-misc.txt                                                                        

# Loop through all files                                                                    
for file in ./*opt.yaml; do                                                                 
    echo "Looking at $file"                                                                 
    slpvecres=$(yq eval-all 'select(.Pass == "slp-vectorizer")' "$file")                    
    loopvecres=$(yq eval-all 'select(.Pass == "loop-vectorize")' "$file")                   
    yq eval-all 'select((.Pass != "slp-vectorizer") and (.Pass != "loop-vectorize") and (.Pass | test("vectorize")))' "$file" >> analyzing-misc.txt                                      

    if [[ -n "$slpvecres" ]]; then                                                          
      echo "$slpvecres" >> analyzing-slp-vectorizer.txt                                     
      echo -e "---" >> analyzing-slp-vectorizer.txt                                         
    fi                                                                                      

    if [[ -n "$loopvecres" ]]; then                                                         
      echo "$loopvecres" >> analyzing-loop-vectorize.txt                                    
      echo -e "---" >> analyzing-loop-vectorize.txt                                         
    fi
done
