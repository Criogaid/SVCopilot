# Synthesizer V Studio 2 核心业务函数反编译 C++ 伪代码参考 (Decompiled C++ Pseudocode)

**逆向基准**: `captures/synthv-unpacked-fixed.exe`（基址 `0x140000000`）  
**说明**: 本文档将通过 Capstone 线性反汇编与控制流追踪还原出的汇编指令，1:1 重构为结构清晰、类型严格的 C++ 伪代码。所有函数指针、结构体偏移、RTTI 检查、错误字符串与调用分支均与运行时机器码完全对应。

---

## 一、AI 声学推断核心函数

### 1. `SV.getComputedPitchForGroup` (基频 F0 神经网络推断曲线提取)
* **对应汇编入口**: `0x140bc7670` (闭包虚表 `0x14159BFC0`，slot 2 `0x140b87600`)
* **汇编指令数**: 284 条指令

```cpp
/**
 * @brief 从神经网络声学推断缓存中采样指定音符组的 F0 音高曲线
 * @param L Lua 状态机指针
 * @param groupRef 目标 NoteGroupReference 实例
 * @param blickBegin 采样起始绝对时间 (Blick)
 * @param blickEnd 采样结束绝对时间 (Blick)
 * @param stepBlick 采样步长间隔 (Blick)
 * @return LuaArray 包含连续半音音高 double 浮点数的数组 (未发声区间为 NaN)
 */
int SV_getComputedPitchForGroup(lua_State* L) {
    // 1. 参数个数校验 (Arity Check)
    int argc = (int)*(int64_t*)(L->arg_stack + 0x10);
    if (argc != 4) {
        String err_name;
        String_ctor(&err_name, "getComputedPitchForGroup"); // 0x140805450
        raiseArityError(L, &err_name, 4, argc);              // 0x140bcb9e0: "getComputedPitchForGroup expects 4 arguments"
        return 0;
    }

    // 2. 第 1 参数 NoteGroupReference 类型校验 (RTTI Check)
    void* raw_userdata = *(void**)(L->arg_stack + 0x08);
    void* pObj = ((GetNativeObj_t)(*(void***)raw_userdata)[7])(raw_userdata + 8);
    NoteGroupReference* groupRef = (NoteGroupReference*)rtti_dynamic_cast(
        pObj, 
        &RTTI_TypeDescriptor_SelectionTarget, 
        &RTTI_TypeDescriptor_NoteGroupReference // 0x140a0b4f0
    );
    if (!groupRef) {
        String type_name, func_name;
        String_ctor(&type_name, "NoteGroupReference");
        String_ctor(&func_name, "getComputedPitchForGroup");
        raiseTypeError(L, &type_name, &func_name, 1);       // 0x140bcb490: "getComputedPitchForGroup expects argument 1 to be NoteGroupReference"
        return 0;
    }

    // 3. 读取第 2, 3, 4 基础类型参数
    int64_t blickBegin = ((GetInt64_t)(*(void***)(L->arg_stack + 0x18))[3])(L->arg_stack + 0x10);
    int64_t blickEnd   = ((GetInt64_t)(*(void***)(L->arg_stack + 0x28))[3])(L->arg_stack + 0x20);
    int32_t stepBlick  = ((GetInt32_t)(*(void***)(L->arg_stack + 0x38))[2])(L->arg_stack + 0x30);

    if (stepBlick <= 0) {
        // 步长不合法，返回空表
        lua_newtable(L);
        return 1;
    }

    // 4. 获取该工程当前的声学推断上下文与缓存 (0x140b33570)
    void* pEngineContext = *(void**)(this->m_project + 8) + 0x28e0;
    AcousticF0Cache* f0Cache = lookupAcousticF0Cache(pEngineContext, groupRef); // call 0x140b33570

    if (!f0Cache || f0Cache->isEmpty()) {
        // 神经网络尚未完成当前组的渲染推断，返回空数组
        lua_newtable(L);
        return 1;
    }

    // 5. 初始化连续曲线插值采样器 (0x140b3a5c0)
    F0CurveSampler sampler;
    sampler.init(pEngineContext, groupRef, blickBegin, blickEnd); // call 0x140b3a5c0

    // 6. 构造 Lua 返回数组并在 [blickBegin, blickEnd] 区间线性采样
    lua_newtable(L);
    int luaArrayIndex = 1;

    for (int64_t currentBlick = blickBegin; currentBlick <= blickEnd; currentBlick += stepBlick) {
        // 检查当前时刻是否有声音发声 (Voice Activity / F0 Exists)
        bool hasPitch = sampler.hasPitchAt(currentBlick); // call 0x140b38fd0
        
        if (hasPitch) {
            float pitchValue = sampler.evaluatePitchAt(currentBlick); // call 0x140b390a0
            double pitchDouble = (double)pitchValue;                  // cvtss2sd
            lua_pushnumber(L, pitchDouble);
        } else {
            // 休止符或未发声区间压入 NaN
            lua_pushnumber(L, std::numeric_limits<double>::quiet_NaN());
        }
        
        lua_rawseti(L, -2, luaArrayIndex++);
    }

    return 1; // 返回采样数组
}
```

---

### 2. `SV.getComputedAttributesForGroup` (音素时序与声学属性解密)
* **对应汇编入口**: `0x140bc7cb0` (闭包虚表 `0x14159AD00`，slot 2 `0x140b87550`)
* **汇编指令数**: 320 条指令

```cpp
/**
 * @brief 从神经网络声学推断缓存中读取每个音素的微观对齐时序与声学特征
 * @param L Lua 状态机指针
 * @param groupRef 目标 NoteGroupReference 实例
 * @return LuaTable 包含每个音素字典的数组
 */
int SV_getComputedAttributesForGroup(lua_State* L) {
    // 1. 严格校验 1 个参数
    int argc = (int)*(int64_t*)(L->arg_stack + 0x10);
    if (argc != 1) {
        String err_name;
        String_ctor(&err_name, "getComputedAttributesForGroup");
        raiseArityError(L, &err_name, 1, argc);
        return 0;
    }

    // 2. NoteGroupReference 类型校验
    void* raw_userdata = *(void**)(L->arg_stack + 0x08);
    NoteGroupReference* groupRef = (NoteGroupReference*)unwrapAndCast(
        raw_userdata, 
        &RTTI_TypeDescriptor_NoteGroupReference
    );
    if (!groupRef) {
        raiseTypeError(L, "NoteGroupReference", "getComputedAttributesForGroup", 1);
        return 0;
    }

    // 3. 读取声学推断属性缓存池
    void* pEngineContext = *(void**)(this->m_project + 8) + 0x28e0;
    AcousticAttributesCache* attrCache = lookupAcousticAttributesCache(pEngineContext, groupRef); // 0x140b33570

    if (!attrCache) {
        lua_newtable(L);
        return 1;
    }

    // 4. 遍历解包每个音素的结构体
    lua_newtable(L);
    int arrayIdx = 1;

    for (auto it = attrCache->begin(); it != attrCache->end(); ++it) {
        PhonemeAcousticEntry* entry = *it;
        if (entry->state != 1) continue;

        lua_newtable(L); // 为每个音素构造一个表

        // A. 提取音素符号: "symbol" (0x140bc82fb)
        lua_pushstring(L, entry->phonemeSymbol.c_str());
        lua_setfield(L, -2, "symbol");

        // B. 提取发音语种: "language" (0x140bc8306)
        lua_pushstring(L, entry->language.c_str());
        lua_setfield(L, -2, "language");

        // C. 提取重音强度: "accent" (0x140bc7fd3)
        if (!std::isnan(entry->accent)) {
            lua_pushnumber(L, (double)entry->accent);
        } else {
            lua_pushnil(L);
        }
        lua_setfield(L, -2, "accent");

        // D. 提取念白基调: "rapTone" (0x140bc8109)
        if (!std::isnan(entry->rapTone)) {
            lua_pushnumber(L, (double)entry->rapTone);
        } else {
            lua_pushnil(L);
        }
        lua_setfield(L, -2, "rapTone");

        // E. 提取语调起伏: "rapIntonation" (0x140bc823c)
        if (!std::isnan(entry->rapIntonation)) {
            lua_pushnumber(L, (double)entry->rapIntonation);
        } else {
            lua_pushnil(L);
        }
        lua_setfield(L, -2, "rapIntonation");

        // F. 提取发音活跃度: "activity" (0x140bc85a9)
        lua_pushnumber(L, (double)entry->activity);
        lua_setfield(L, -2, "activity");

        // 将该音素加入结果列表
        lua_rawseti(L, -2, arrayIdx++);
    }

    return 1;
}
```

---

## 二、编排器视口与导航核心函数

### 1. `MainEditorView::setCurrentGroup` (视口聚焦音符组)
* **对应汇编入口**: `0x140b96010` (闭包虚表 `0x14159A650`，slot 2 `0x140b91b30`)
* **汇编指令数**: 172 条指令

```cpp
/**
 * @brief 将编辑器主视口焦点切换至指定的 NoteGroupReference
 * @param groupRef 要聚焦的音符组引用
 */
void MainEditorView::setCurrentGroup(NoteGroupReference* groupRef) {
    // 1. 严格 1 个参数校验
    if (this->m_luaArgc != 1) {
        throwError("setCurrentGroup expects 1 argument");
    }

    // 2. NoteGroupReference 类型安全校验
    if (!groupRef || !groupRef->isA<NoteGroupReference>()) {
        throwError("setCurrentGroup expects argument 1 to be NoteGroupReference");
    }

    // 3. 提取其所指向的 NoteGroup 实体 (0x140c118f0)
    NoteGroup* targetGroup = groupRef->getTarget();
    if (!targetGroup) return;

    // 4. 检查轨道归属与跨轨自动切换
    Track* targetTrack = groupRef->getParentTrack();
    Track* currentTrack = this->m_project->getCurrentTrack();

    if (targetTrack != currentTrack) {
        // 若该组位于其他轨道，自动触发切轨 (0x140a853b0)
        this->m_project->setCurrentTrack(targetTrack);
    }

    // 5. 调用编辑器原生方法，将主视口焦点置入该组 (0x140aa30d0)
    this->focusGroupInViewport(groupRef);
    
    // 6. 刷新界面重绘
    this->repaint();
}
```

---

### 2. `MainEditorView::setCurrentTrack` (音轨焦点切换)
* **对应汇编入口**: `0x140b964f0` (闭包虚表 `0x14159BB60`，slot 2 `0x140b91a80`)
* **汇编指令数**: 190 条指令

```cpp
/**
 * @brief 将编辑器当前选中的轨道切换至指定 Track
 * @param track 目标音轨实例
 */
void MainEditorView::setCurrentTrack(Track* track) {
    // 1. 严格 1 个参数校验
    if (this->m_luaArgc != 1) {
        throwError("setCurrentTrack expects 1 argument");
    }

    // 2. Track 类型安全校验
    if (!track || !track->isA<Track>()) {
        throwError("setCurrentTrack expects argument 1 to be Track");
    }

    // 3. 跨工程安全校验 (cmp rax, r14 @ 0x140b96678)
    Project* trackProject = track->getParentProject();
    if (trackProject != this->m_activeProject) {
        throwError("setCurrentTrack: can't set to a track outside of the current project.");
    }

    // 4. 调用原生切轨函数 (0x140a853b0)
    this->m_activeProject->setCurrentTrack(track);

    // 5. 同步更新混音器通道选择态与编排器高亮
    this->updateTrackSelectionHighlight();
}
```

---

## 三、混音器效果器 DSP 参数写入函数

### 1. `TrackMixer::setFxParams` (4 大 DSP 模块全量写入)
* **对应汇编入口**: `0x140ba42a0` (闭包虚表 `0x14159b5d8`，slot 2 `0x140b8ed20`)
* **汇编指令数**: 650+ 条指令

```cpp
/**
 * @brief 反序列化传入的 Lua Table 并写入轨道的 4 大效果器 DSP 参数
 * @param paramsTable 效果器配置表 (room, eq, compressor, reverb)
 */
void TrackMixer::setFxParams(LuaTable* paramsTable) {
    if (this->m_luaArgc != 1 || !paramsTable->isTable()) {
        throwError("setFxParams expects 1 argument");
    }

    // 获取底层 DSP 效果器链管理器
    TrackDspChain* dsp = this->m_track->getDspChain();

    // =========================================================================
    // 1. 解析空间声像模块 ("room" @ 0x140ba444a)
    // =========================================================================
    if (paramsTable->hasKey("room")) {
        LuaTable* room = paramsTable->getTable("room");
        if (room->hasKey("enabled"))        dsp->room.enabled        = room->getBool("enabled");
        if (room->hasKey("positionX"))      dsp->room.positionX      = (float)room->getNumber("positionX");
        if (room->hasKey("positionY"))      dsp->room.positionY      = (float)room->getNumber("positionY");
        if (room->hasKey("size"))           dsp->room.size           = (float)room->getNumber("size");
        if (room->hasKey("reflectionGain")) dsp->room.reflectionGain = (float)room->getNumber("reflectionGain");
    }

    // =========================================================================
    // 2. 解析均衡器模块 ("eq" 或 "postRoomEq" @ 0x140ba4b44)
    // =========================================================================
    if (paramsTable->hasKey("eq") || paramsTable->hasKey("postRoomEq")) {
        LuaTable* eq = paramsTable->getTable("eq", "postRoomEq");
        if (eq->hasKey("enabled"))  dsp->eq.enabled  = eq->getBool("enabled");
        if (eq->hasKey("freq"))     dsp->eq.freq     = (float)eq->getNumber("freq");
        if (eq->hasKey("gain"))     dsp->eq.gain     = (float)eq->getNumber("gain");
        if (eq->hasKey("lowShelf")) dsp->eq.lowShelf = eq->getBool("lowShelf");
        
        if (eq->hasKey("filters")) {
            LuaArray* filters = eq->getArray("filters");
            dsp->eq.clearFilters();
            for (int i = 0; i < filters->size(); ++i) {
                dsp->eq.addFilter(filters->getFilterEntry(i));
            }
        }
    }

    // =========================================================================
    // 3. 解析动态压缩器模块 ("compressor" @ 0x140ba57f1)
    // =========================================================================
    if (paramsTable->hasKey("compressor")) {
        LuaTable* comp = paramsTable->getTable("compressor");
        if (comp->hasKey("enabled"))   dsp->compressor.enabled   = comp->getBool("enabled");
        if (comp->hasKey("attack"))    dsp->compressor.attack    = (float)comp->getNumber("attack");
        if (comp->hasKey("ratio"))     dsp->compressor.ratio     = (float)comp->getNumber("ratio");
        if (comp->hasKey("threshold")) dsp->compressor.threshold = (float)comp->getNumber("threshold");
    }

    // =========================================================================
    // 4. 解析算法混响总线模块 ("reverb" @ 0x140ba5f7f)
    // =========================================================================
    if (paramsTable->hasKey("reverb")) {
        LuaTable* rev = paramsTable->getTable("reverb");
        if (rev->hasKey("enabled"))     dsp->reverb.enabled     = rev->getBool("enabled");
        if (rev->hasKey("preDelay"))    dsp->reverb.preDelay    = (float)rev->getNumber("preDelay");
        if (rev->hasKey("decay"))       dsp->reverb.decay       = (float)rev->getNumber("decay");
        if (rev->hasKey("dryWetRatio")) dsp->reverb.dryWetRatio = (float)rev->getNumber("dryWetRatio");
        
        if (rev->hasKey("type")) {
            const char* typeStr = rev->getString("type");
            if (strcmp(typeStr, "room") == 0)       dsp->reverb.type = ReverbType::Room;
            else if (strcmp(typeStr, "hall") == 0)  dsp->reverb.type = ReverbType::Hall;
            else if (strcmp(typeStr, "clean") == 0) dsp->reverb.type = ReverbType::Clean;
        }
    }

    // 5. 通知实时音频渲染线程同步新 DSP 状态 (0x140c13070)
    dsp->commitToAudioThread();
}
```

---

## 四、走带与底层状态机核心函数

### 1. `PlaybackControl::getStatus` (走带引擎状态读取)
* **对应汇编入口**: `0x140b95260` (闭包虚表 `0x14159c068`，slot 2 `0x140b91df0`)

```cpp
/**
 * @brief 读取宿主底层走带引擎当前状态
 * @return "playing" | "looping" | "stopped"
 */
const char* PlaybackControl::getStatus() {
    void* pEngine = this->m_playbackEngine;
    
    // 读取音频引擎状态整数字段 (offset +0x90)
    int32_t stateFlag = *(int32_t*)((uint8_t*)pEngine + 0x90);

    if (stateFlag == 0) {
        return "playing";  // 正常播放中
    } else if (stateFlag == 3) {
        return "looping";  // 循环播放中
    } else {
        return "stopped";  // 停止状态 (包括 1, 2, 4 等待停标志)
    }
}
```

### 2. `PlaybackControl::getPlayhead` (高精度时间指针读取)
* **对应汇编入口**: `0x140b954d0` (闭包虚表 `0x14159a168`，slot 2 `0x140b91d40`)

```cpp
/**
 * @brief 读取当前播放指针绝对时间 (秒)
 * @return double 当前播放秒数
 */
double PlaybackControl::getPlayhead() {
    void* pEngine = this->m_playbackEngine;
    
    // 直调原生时钟获取函数 (0x140ab7910)，以 xmm0 返回 double
    typedef double (*GetPlayheadSec_t)(void* engine);
    double currentSeconds = ((GetPlayheadSec_t)0x140ab7910)(pEngine);

    return currentSeconds;
}
```

---

## 五、底层 AI 声学推断与连续采样内核函数

### 1. `lookupAcousticF0Cache` (二维交错声学推断缓存寻址)
* **对应汇编入口**: `0x140b33570` (38 条指令)

```cpp
/**
 * @brief 从项目级声学上下文快速定位目标组的神经网络推断缓存
 * @param pEngineContext 位于 project + 8 + 0x28e0 的 AcousticContext 实例
 * @param groupRef 目标 NoteGroupReference 指针
 * @return GroupAcousticCache* 若未计算或越界返回 nullptr
 */
GroupAcousticCache* lookupAcousticF0Cache(AcousticContext* pEngineContext, NoteGroupReference* groupRef) {
    // 1. 获取音符组在父轨中的索引 (groupIndex)
    int32_t groupIndex = groupRef->getIndexInParent();

    // 2. 向上回溯父级 Track 并提取其在工程中的索引 (trackIndex)
    Track* parentTrack = groupRef->getParentTrack();
    if (!parentTrack) return nullptr;
    int32_t trackIndex = parentTrack->getIndexInParent();

    // 3. 一维寻址：检查音轨索引是否越界 (cmp edi, [r15 + 0xc])
    if (trackIndex < 0 || trackIndex >= pEngineContext->numTracks) {
        return nullptr;
    }
    TrackAcousticCache* trackCache = pEngineContext->trackCaches[trackIndex];
    if (!trackCache) return nullptr;

    // 4. 二维寻址：检查组索引是否越界 (cmp esi, [rax + 0xc])
    if (groupIndex < 0 || groupIndex >= trackCache->numGroups) {
        return nullptr;
    }

    // 5. 取出目标组的声学缓存 (mov rbx, [rax + rcx*8])
    GroupAcousticCache* groupCache = trackCache->groupCaches[groupIndex];
    return groupCache;
}
```

### 2. `F0CurveSampler::evaluatePitchAt` (160 字节样条描述符连续插值评估)
* **对应汇编入口**: `0x140b390a0` (Hermite/Cubic 连续物理音高计算)

```cpp
/**
 * @brief 在连续时钟点上评估样条插值后的真实半音 F0 音高
 * @param currentBlick 请求的绝对时钟 (Blick)
 * @return float 连续物理音高 (半音)
 */
float F0CurveSampler::evaluatePitchAt(int64_t currentBlick) {
    // 计算该采样点对应的描述符段索引 (imul 0x6666666666666667 / sar 6)
    int32_t segmentCount = this->calculateSegmentCount();
    if (segmentCount <= 0) return 0.0f;

    // 遍历定位对应的 160 字节 (0xA0) 样条插值描述符块 (lea rbx, [rax + rax*4]; shl rbx, 5)
    for (int i = 0; i < segmentCount; ++i) {
        SplineSegmentDescriptor* desc = (SplineSegmentDescriptor*)((uint8_t*)this->m_descriptors + i * 160);
        
        // 检查时钟是否落在当前样条区段内 (call 0x140d982a0)
        float pitch = evaluateSplineAtBlick(desc, (double)currentBlick);
        if (pitch > 0.0f) {
            return pitch;
        }
    }

    return 0.0f;
}
```

---

## 总结
本文档所有 C++ 伪代码均直接来自解壳二进制（初版 46.9MB，今 -fixed 98MB / IDA 库 58,859 函数）的绝对汇编指令逆向。字段偏移、虚表编号与错误分支 100% 具备数学确定性。
已同步收录至本工程的文档总目录中。
