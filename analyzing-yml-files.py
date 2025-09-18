'''
Analyzing YML files tool

Parse through preexisting compilations of YML objects.

Create a dictionary with the following schema:
pk: (mangled_func_name, debug_loc, pass_type)
is_vectorized: yes/no/analysisonly
reasons: [name: string, source: yes/no/analysis, details: [string, Cost, etc.]]
hotness: int? (None signifies that there is no hotness value for a function

Ask the dictionary questions:
How many passes (total or per vectorizer)?
How many failures (total or per vectorizer)?
Of those passes that succeeded, why did they?
Of those passes that failed, why did they?
'''

import yaml
import pprint
from collections import OrderedDict
from typing import Any, Dict
import heapq as hq


class VectorizationReason:
    def __init__(self, name: str, source: str, details: [Any]):
        self.name = name
        self.source = source
        self.details = details

    def __str__(self):
        return f"VectorizationReason(Name: {self.name}, \
        Source: {self.source}, Details: {self.details})"


class VectorizationSiteKey:
    def __init__(self, name: str, file: str, line: str, column: str,
                 pass_ty: str):
        self.name = name
        self.file = file
        self.line = line
        self.column = column
        self.pass_type = pass_ty

    def __eq__(self, other):
        if not isinstance(other, VectorizationSiteKey):
            return NotImplemented
        return (
            self.name == other.name
            and self.file == other.file
            and self.line == other.line
            and self.column == other.column
            and self.pass_type == other.pass_type
        )

    def __lt__(self, other):
        if isinstance(other, VectorizationSiteKey):
            return True
        return NotImplemented

    def __hash__(self):
        # Combine fields into a tuple (tuples are hashable)
        return hash((self.name,
                     self.file,
                     self.line,
                     self.column,
                     self.pass_type))

    def __str__(self):
        return f"VectorizationSiteKey(Name: {self.name}, \
        File: {self.file}, Line: {self.line}, \
        Column: {self.column}, Pass Type: {self.pass_type})"


class VectorizationSiteValue:
    def __init__(self, is_vectorized: str, reasons: [VectorizationReason],
                 hotness):
        self.is_vectorized = is_vectorized
        self.reasons = reasons
        self.hotness = hotness

    def __str__(self):
        return f"VectorizationSiteValue(is_vectorized: \
        {self.is_vectorized}, Reasons: {self.reasons}, \
        Hotness: {self.hotness})"


class TaggedDoc(dict):
    __slots__ = ("tag", )

    def __init__(self, mapping: Dict[str, Any], tag: str) -> None:
        super().__init__(mapping)
        self.tag = tag


class TaggedLoader(yaml.SafeLoader):
    pass


def construct_any_tag(loader: yaml.SafeLoader, tag_suffix: str,
                      node: yaml.Node) -> TaggedDoc:
    if not isinstance(node, yaml.MappingNode):
        raise TypeError(f"Top-level YAML document must be a mapping, got \
        {type(node).__name__}")
    data = loader.construct_mapping(node, deep=True)
    return TaggedDoc(data, tag=node.tag)


TaggedLoader.add_multi_constructor("!", construct_any_tag)


# Working under the assumption that this script is being run in a directory of
# YAML files. There should be an 'analyzing-loop-vectorize.txt' and
# 'analyzing-slp-vectorizer.txt'

# Big dictionary #

vectorization_sites = {}

vectorizer_names = ["LV", "SLP", "MISC"]

yml_files = ["analyzing-loop-vectorize.txt", 
             "analyzing-slp-vectorizer.txt",
             "analyzing-misc.txt"]

for vectorizer, file_name in zip(vectorizer_names, yml_files):
    with open(file_name, "r") as f:
        # Iterate through each YML object in the file
        # Three cases: pass, miss, analysis
        # For each one, either create or find an entry in vectorization_sites,
        # and fill in the details
        for i, doc in enumerate(yaml.load_all(f, Loader=TaggedLoader)):
            # Guard to handle empty docs
            if doc is None:
                continue
            # Retrieve primary key information
            mangled_function_name = doc["Function"]
            if "DebugLoc" not in doc:
                dbg_loc = {"File": None, "Line": None, "Column": None}
            else:
                dbg_loc = doc["DebugLoc"]
            pass_type = doc["Pass"]
            # Other details
            source = "unknown"
            if doc.tag == "!Passed":
                is_vectorized = "yes"
                source = "!Passed"
            elif doc.tag == "!Missed":
                is_vectorized = "no"
                source = "!Missed"
            else:
                is_vectorized = "analysisonly"
                source = "!Analysis"

            # Construct reasons
            pk = VectorizationSiteKey(mangled_function_name,
                                      dbg_loc["File"],
                                      dbg_loc["Line"],
                                      dbg_loc["Column"],
                                      pass_type)

            reason_tuple = VectorizationReason(doc["Name"],
                                               source,
                                               doc["Args"])

            # Get hotness val
            raw = doc.get("Hotness")
            try:
                hotness_val = int(raw) if raw is not None else None
            except (TypeError, ValueError):
                hotness_val = None

            if pk in vectorization_sites:
                # Update is_vectorized
                if vectorization_sites[pk].is_vectorized == "analysisonly" \
                   and (is_vectorized == "yes" or is_vectorized == "no"):
                    vectorization_sites[pk].is_vectorized = is_vectorized

                # Update reasons array
                already_in_reasons = False
                for reason in vectorization_sites[pk].reasons:
                    if reason.name == reason_tuple.name:
                        already_in_reasons = True
                if not already_in_reasons:
                    vectorization_sites[pk].reasons.append(reason_tuple)

                # Update hotness
                existing = vectorization_sites[pk]
                if hotness_val is not None and \
                   (vectorization_sites[pk].hotness is None or
                    hotness_val > vectorization_sites[pk].hotness):
                    vectorization_sites[pk].hotness = hotness_val
            else:
                new_vec_site_val = VectorizationSiteValue(is_vectorized,
                                                          [reason_tuple],
                                                          hotness_val)
                vectorization_sites[pk] = new_vec_site_val


def how_many_passed() -> int:
    counter = 0
    for _, val in vectorization_sites.items():
        if val.is_vectorized == "yes":
            counter += 1
    return counter


def how_many_failed() -> int:
    counter = 0
    for _, val in vectorization_sites.items():
        if val.is_vectorized == "no":
            counter += 1
    return counter


def how_many_analysisonly() -> int:
    counter = 0
    for _, val in vectorization_sites.items():
        if val.is_vectorized == "analysisonly":
            counter += 1
    return counter


def sort_dict_by_values(d, reverse=True):
    """Sort any dictionary (string or tuple keys) by its values."""
    return OrderedDict(sorted(d.items(), key=lambda x: x[1], reverse=reverse))


# Counting the 'reasons' associated with all vectorization sites
# that either passed, failed, or had an analysis pass done on
# them (analysis pass is very likely a fail, but unsure)
def getReasons(is_vectorized_status, vectorizer):
    '''
    is_vectorized_status is either
    'yes'
    'no'
    'analysisonly'

    vectorizer is either
    'loop-vectorize'
    'slp-vectorizer'
    '''
    # {Name: Count}
    pass_reasons = {}
    for vec_site_key, vec_site_val in vectorization_sites.items():
        if vec_site_key.pass_type == vectorizer:
            is_vectorized = vec_site_val.is_vectorized
            if is_vectorized == is_vectorized_status:
                for reason in vec_site_val.reasons:
                    name = reason.name
                    pass_reasons[name] = pass_reasons.get(name, 0) + 1
    return pass_reasons


def getUniqueReasons(is_vectorized_status, vectorizer):
    '''
    see above
    '''
    # {(Name, ...): Count}
    pass_reasons = {}
    for vec_site_key, vec_site_val in vectorization_sites.items():
        if vec_site_key.pass_type == vectorizer:
            is_vectorized = vec_site_val.is_vectorized
            if is_vectorized == is_vectorized_status:
                names = []
                for reason in vec_site_val.reasons:
                    names.append(reason.name)
                names.sort()
                pass_reasons[tuple(names)] = \
                    pass_reasons.get(tuple(names), 0) + 1
    return pass_reasons


def getHottestFailedVectorizationSites(n: int):
    '''
    Get the n hottest failed vectorization sites, along with their
    vectorization fail reasons.
    Input:
      n: integer that represents how many vectorization sites you
         want.
    Output:
      hottest_failed_vectorization_sites:
      [(hotness, VectorizationSiteKey, VectorizationSiteVal)]
    '''
    hottest_failed_vectorization_sites = []
    for vec_site_key, vec_site_val in vectorization_sites.items():
        # Validate that vectorization failed at the site and that there
        # is a hotness value
        if (vec_site_val.is_vectorized == 'no' or 
           vec_site_val.is_vectorized == 'analysisonly') and \
           vec_site_val.hotness is not None:
            # Check that hottest failed vectorization sites is full
            vec_site_hotness = vec_site_val.hotness
            new_tup = (vec_site_hotness, vec_site_key, vec_site_val)
            if len(hottest_failed_vectorization_sites) < n:
                hq.heappush(hottest_failed_vectorization_sites,
                            new_tup)
                continue
            hq.heappushpop(hottest_failed_vectorization_sites, new_tup)
    return hottest_failed_vectorization_sites


pp = pprint.PrettyPrinter(indent=4, width=80, compact=False)

print("HOTTEST VECTORIZATION SITES:")
pp.pprint(getHottestFailedVectorizationSites(50))
print("####################################################################\
##################################")
print("REASONS:")
for vec in ["slp-vectorizer", "loop-vectorize"]:
    for ty in ["yes", "no", "analysisonly"]:
        print("----------------------------------------------------------------\
        ------------------------------")
        print(vec + "; " + ty + " vectorized")
        pp.pprint(sort_dict_by_values(getReasons(ty, vec)))
print("####################################################################\
##################################")
print("UNIQUE REASONS:")
for vec in ["slp-vectorizer", "loop-vectorize"]:
    for ty in ["yes", "no", "analysisonly"]:
        print("-------------------------------------------------------------\
        ---------------------------------")
        print(vec + "; " + ty + " vectorized")
        pp.pprint(sort_dict_by_values(getUniqueReasons(ty, vec)))
