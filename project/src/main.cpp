// hulk - ReXGlue Recompiled Project

#include <rex/app/title_app.h>

#include "generated/default/hulk_init.h"

class HulkApp : public rex::app::TitleApp {
 public:
  HulkApp() : TitleApp("hulk", kPPCImageConfig) {}
};

REX_TITLE_APP(HulkApp)
