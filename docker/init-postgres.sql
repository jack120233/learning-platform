\getenv app_password APP_DB_PASSWORD
CREATE ROLE learning LOGIN PASSWORD :'app_password';
ALTER DATABASE learning_platform OWNER TO learning;
