"""
BetterConfigAJM.py

More streamlined ConfigParser with fewer options available. Inherits from ConfigParser

"""

import configparser
from pathlib import Path

from typing import ClassVar, Optional, Union, Callable
# TYPE_CHECKING is always false at runtime (why remains a mystery?),
# so if TYPE_CHECKING import XXXX won't actually be imported. Having the Logger type hint below
# in single quotes allows type hinting without importing. This is also good for preventing circular imports
from logging import Logger
from BetterConfigAJM import MISC_PROJECT_DIR, PROJECT_ROOT


class DefaultConfigValues:
    DEFAULT_SOURCE_DIR = Path(MISC_PROJECT_DIR / 'source_files')
    DEFAULT_CONFIG_FILENAME = "config.ini"
    DEFAULT_CONFIG_DIR = Path(PROJECT_ROOT, "cfg")

    STR_DEFAULT_AS_PREFIX = "DEFAULT_"
    STR_DEFAULT_AS_SUFFIX = "_DEFAULT"

    DEFAULT_BY_CONFIG_CAT: ClassVar[dict]
    INTERPOLATION_DEFAULT: ClassVar[configparser.Interpolation] = configparser.BasicInterpolation()

    def __init__(self):
        if type(self) is DefaultConfigValues:
            raise TypeError(f"{self.__class__.__name__} cannot be instantiated directly")

    @classmethod
    def _get_default_by_config_category(cls) -> dict:
        """
        Reset the stored default mapping for configuration categories and return the
        newly initialized mapping.

        This class-level operation clears any previously established defaults by
        replacing the current mapping with an empty one. The initialized mapping is then
        returned so it can be used by the caller.

        :return: The newly initialized empty default mapping for configuration
            categories.
        """
        cls.DEFAULT_BY_CONFIG_CAT = {}
        return cls.DEFAULT_BY_CONFIG_CAT


class BetterConfigAJM(configparser.ConfigParser, DefaultConfigValues):
    def __init__(self, config_filename: Optional[str] = None,
                 config_dir: Optional[Union[str, Path]] = None, logger=None, **kwargs):
        super().__init__()

        kwargs.setdefault('interpolation', self.__class__.INTERPOLATION_DEFAULT)
        self._interpolation = kwargs['interpolation']

        self._get_default_by_config_category()
        self._set_defaults()
        self.config_filename = config_filename or self.__class__.DEFAULT_CONFIG_FILENAME
        self.config_dir = config_dir or self.__class__.DEFAULT_CONFIG_DIR
        self.config_dir: Path = Path(self.config_dir)

        if logger:
            self._logger = logger
        else:
            self._logger = Logger("DUMMY_LOGGER")

        self.default_config = [
            self._get_config_sections()
        ]

        self.config_list_dict = kwargs.get('config_list_dict', self.default_config)
        self.config_location = Path(self.config_dir, self.config_filename).resolve()

    @classmethod
    def _set_defaults(cls):
        for cat_key, cat_values in cls.DEFAULT_BY_CONFIG_CAT.items():
            for key, value in cat_values.items():
                setattr(cls, key, value)
                # print(f"set attr {key} to {getattr(cls, key)}")

    @staticmethod
    def _rekey_dict(key_str_to_remove: str, dict_to_rekey: dict,
                    if_restrictions: Optional[Callable[[str], bool]] = None) -> dict:
        rekeyed = {key.replace(key_str_to_remove, '').lower(): value
                   for key, value in dict_to_rekey.items()
                   if if_restrictions is None or if_restrictions(key)}
        return rekeyed

    @classmethod
    def _get_default_config_section(cls, master_dict, key_str_to_remove=None, dict_to_rekey=None,
                                    rekey_restrictions=None, section_restrictions=None) -> dict:
        """Transforms master dictionary sections using filtered key normalization"""
        return {
            section: cls._rekey_dict(key_str_to_remove, (dict_to_rekey
                                                         if dict_to_rekey is not None
                                                         else value),
                                     if_restrictions=rekey_restrictions)

            for section, value in master_dict.items()
            if section_restrictions is None or section_restrictions(section)
        }

    @staticmethod
    def _class_constants_to_dict(source_class: type) -> dict:
        return {
            key: getattr(source_class, key)
            for key in dir(source_class)
            if key.isupper()
        }

    @classmethod
    def _get_config_sections(cls) -> dict:
        return {
            **cls._get_default_config_section(master_dict=cls.DEFAULT_BY_CONFIG_CAT,
                                              key_str_to_remove=cls.STR_DEFAULT_AS_PREFIX,
                                              section_restrictions=lambda k: not k.endswith("_COLUMNS")
                                              ),
        }

    def _config_get_set(self, section: str, option: str) -> set[str]:
        return {
            item.strip()
            for item in self.get(section, option).split(",")
            if item.strip()
        }

    def _read_config(self):
        if self.config_location.is_file():
            try:
                self.read(self.config_location)
                self._logger.info(f"config successfully read from {self.config_location}")
            except configparser.Error as e:
                self._logger.error(e, exc_info=True)
                raise e
        else:
            try:
                raise FileNotFoundError(f"Could not find config file {self.config_location}")
            except FileNotFoundError as e:
                self._logger.error(e, exc_info=True)
                raise e

    def _write_config(self):  # , config_list_dict: List[dict]):
        def _file_io(location):
            with open(location, 'w') as f:
                self.write(f)
            self._logger.info(f'Config written to {location}.')
            return location

        # noinspection unresolved-references
        if self.config_dir.is_dir():
            self._logger.debug(f"config directory ({self.config_dir}) found")
            pass
        else:
            # noinspection unresolved-references
            self.config_dir.mkdir()
            self._logger.debug(f"config directory ({self.config_dir}) created")

        if not self.config_location.is_file():
            try:
                self['DEFAULT'] = self.config_list_dict[0]['DEFAULT']
            except KeyError:
                try:
                    raise KeyError("DEFAULT key must always be first in the config_list_dict")
                except KeyError as e:
                    self._logger.error(e, exc_info=True)
                    raise e
                except AttributeError as e:
                    self._logger.error(e, exc_info=True)
                    raise e

            for i in self.config_list_dict:
                for key, value in i.items():
                    if key != 'DEFAULT':
                        self[key] = value
            # then write the config to a file
            _file_io(self.config_location)
        else:
            self._logger.info(f"config file \'{self.config_location}\' detected")

    def GetConfig(self):
        """
        get_config() either builds a .ini config file from a given list_dict
        (self.config_list_dict) OR reads it from a given path (self.config_location).
        """
        # if a config location is given and the file exists, then read from it
        if self.config_location and self.config_location.is_file():
            self._logger.info("Given config location exists, attempting read.")
            self._read_config()
        # if a config list dict AND a config location are given,
        # then write it to the given location, and read it back into a variable
        elif self.config_list_dict is not None and self.config_location is not None:
            self._logger.info("list dict AND config_location given, attempting to write ListDict to location")
            self._write_config()
            self._logger.info("Reading config back into variable...")
            self._read_config()
        # if a config location is not given, but a config list dict IS,
        # then write it to the default location, and read it back into a variable
        elif self.config_location is None and self.config_list_dict is not None:
            # TODO: deprecated, should be deleted?
            self._write_config()
            self._read_config()
        else:
            raise AttributeError("GetConfig requires either "
                                 "a valid config location, "
                                 "or a list_dict of configuration params")
        return self


if __name__ == '__main__':
    config = BetterConfigAJM(config_list_dict=[{"DEFAULT": {'key': 'value'}}])
    config.GetConfig()
    k = config.get('DEFAULT', 'key')
    print(k)
