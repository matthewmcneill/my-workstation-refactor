terraform {
  backend "gcs" {
    project                     = "am-tfstate"
    bucket                      = "am-tfstate"
    prefix                      = "my-workstation"
    impersonate_service_account = "terraform@am-tfstate.iam.gserviceaccount.com"
  }
  #experiments = [module_variable_optional_attrs]
}