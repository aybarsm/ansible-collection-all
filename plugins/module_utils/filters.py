def combine(d1, d2, recursive=False, list_merge="replace"):
    result = dict(d1)
    for k, v in d2.items():
        if (
            recursive 
            and k in result 
            and isinstance(result[k], dict) 
            and isinstance(v, dict)
        ):
            result[k] = combine(result[k], v, recursive=True, list_merge=list_merge)

        elif isinstance(result.get(k), list) and isinstance(v, list):
            if list_merge == "replace":
                result[k] = v
            elif list_merge == "append":
                result[k] = result[k] + v
            elif list_merge == "append_rp":
                result[k] = list({*result[k], *v})
            elif list_merge == "prepend":
                result[k] = v + result[k]
            elif list_merge == "prepend_rp":
                result[k] = list({*v, *result[k]})
            elif list_merge == "keep":
                pass  # keep old list
            else:
                result[k] = v
        else:
            result[k] = v
    return result
