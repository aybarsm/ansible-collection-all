import typing as T

class Helper:
    @staticmethod
    def serialize(value) -> str:
        if isinstance(value, T.Mapping):
            parts = []
            for k, v in sorted(value.items()):
                ser_v = Helper.serialize(v)
                parts.append(f"{k}={ser_v}")
            return ','.join(parts)
        elif isinstance(value, T.Iterable):
            parts = []
            for item in value:
                parts.append(Helper.serialize(item))
            return ','.join(parts)
        elif isinstance(value, bool):
            return '1' if value else '0'
        elif isinstance(value, (int, float, str)):
            return str(value)
        else:
            raise ValueError(f"Unsupported type: {type(value)}")

    @staticmethod
    def pvesh_flatten_args(params: T.Mapping, **kwargs) -> str:
        unpack = kwargs.pop('unpack', [])
        args = []

        for key, value in sorted(params.items()):
            if isinstance(value, T.Iterable):
                if key in unpack:
                    for i, item in enumerate(value):
                        indexed_key = f"{key}{i}"
                        ser_item = Helper.serialize(item)
                        if any(c in ser_item for c in (' ', ',', '=')):
                            ser_item = f'"{ser_item}"'
                        args.append(f"--{indexed_key} {ser_item}")
                else:
                    args.append(f"--{key} {ser_value}")
            else:
                ser_value = Helper.serialize(value)
                if any(c in ser_value for c in (' ', ',', '=')):
                    ser_value = f'"{ser_value}"'
                args.append(f"--{key} {ser_value}")
        
        return ' '.join(args)