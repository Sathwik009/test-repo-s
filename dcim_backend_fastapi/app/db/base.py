# app/db/base.py
import os
from sqlalchemy.orm import declarative_base, DeclarativeMeta

def get_schema_name() -> str:
    """Get database schema name from environment variable, default to 'dcim'."""
    return os.getenv("DB_SCHEMA", "dcim")


class CustomDeclarativeMeta(DeclarativeMeta):
    """Custom metaclass that automatically adds schema to __table_args__"""
    
    def __init__(cls, classname, bases, dict_):
        # Call parent init first
        super().__init__(classname, bases, dict_)
        
        # Only process if this is a mapped class (has __tablename__)
        if hasattr(cls, '__tablename__') and not classname.startswith('_'):
            # Get existing __table_args__ or create new one
            table_args = getattr(cls, '__table_args__', None)
            
            # Convert to dict if it's a dict, otherwise create new dict
            if table_args is None:
                table_args = {}
            elif isinstance(table_args, dict):
                table_args = dict(table_args)  # Make a copy
            elif isinstance(table_args, tuple):
                # If it's a tuple, convert to dict (last element should be dict)
                if table_args and isinstance(table_args[-1], dict):
                    table_args = dict(table_args[-1])
                else:
                    table_args = {}
            
            # Set schema if not already set
            if 'schema' not in table_args or table_args['schema'] == 'dcim':
                table_args['schema'] = get_schema_name()
            
            # Update the class attribute
            cls.__table_args__ = table_args


# Create Base with custom metaclass
Base = declarative_base(metaclass=CustomDeclarativeMeta)
