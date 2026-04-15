#!/bin/bash

# 测试视频帧截取API的curl脚本

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 服务地址
BASE_URL="http://localhost:8000"

# 测试视频文件
TEST_VIDEO="demo_video.mp4"

# 创建测试视频的函数
create_test_video() {
    echo -e "${YELLOW}创建测试视频...${NC}"
    
    # 检查是否已存在
    if [ -f "$TEST_VIDEO" ]; then
        echo -e "${GREEN}测试视频已存在: $TEST_VIDEO${NC}"
        return 0
    fi
    
    # 使用ffmpeg创建测试视频
    echo -e "使用ffmpeg创建10秒测试视频..."
    
    ffmpeg -f lavfi -i testsrc=duration=10:size=640x480:rate=30 \
           -vf "drawtext=text='Test Video':fontcolor=white:fontsize=24:box=1:boxcolor=black@0.5:boxborderw=5:x=(w-text_w)/2:y=(h-text_h)/2, \
                drawtext=text='%{pts\:hms}':fontcolor=white:fontsize=20:box=1:boxcolor=black@0.5:boxborderw=5:x=10:y=10" \
           -c:v libx264 -preset ultrafast -pix_fmt yuv420p \
           "$TEST_VIDEO" 2>/dev/null
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}测试视频创建成功: $TEST_VIDEO${NC}"
        return 0
    else
        echo -e "${RED}测试视频创建失败${NC}"
        echo "请手动准备一个MP4视频文件进行测试"
        return 1
    fi
}

# 检查服务状态的函数
check_service() {
    echo -e "${YELLOW}检查服务状态...${NC}"
    
    for i in {1..10}; do
        if curl -s "$BASE_URL/health" > /dev/null; then
            echo -e "${GREEN}服务运行正常${NC}"
            return 0
        fi
        
        if [ $i -lt 10 ]; then
            echo "等待服务启动 ($i/10)..."
            sleep 1
        fi
    done
    
    echo -e "${RED}服务未启动${NC}"
    echo "请先启动服务:"
    echo "  python run.py"
    echo "  或"
    echo "  uvicorn main:app --reload --host 0.0.0.0 --port 8000"
    return 1
}

# 测试截取第2秒的帧
test_extract_frame() {
    local timestamp="${1:-2.0}"
    
    echo -e "${YELLOW}测试截取第 $timestamp 秒的帧...${NC}"
    
    if [ ! -f "$TEST_VIDEO" ]; then
        echo -e "${RED}测试视频不存在: $TEST_VIDEO${NC}"
        return 1
    fi
    
    # 使用curl上传视频并截取帧
    response=$(curl -s -X POST "$BASE_URL/api/video/extract-frame" \
        -F "file=@$TEST_VIDEO" \
        -F "timestamp=$timestamp")
    
    # 检查响应
    if echo "$response" | grep -q '"success":true'; then
        echo -e "${GREEN}截取成功！${NC}"
        
        # 提取信息
        image_url=$(echo "$response" | grep -o '"image_url":"[^"]*' | cut -d'"' -f4)
        filename=$(echo "$response" | grep -o '"filename":"[^"]*' | cut -d'"' -f4)
        
        echo "  视频文件: $filename"
        echo "  图片URL: $BASE_URL$image_url"
        
        # 尝试下载图片
        if [ -n "$image_url" ]; then
            echo "  下载截取的图片..."
            curl -s "$BASE_URL$image_url" -o "frame_at_${timestamp}s.jpg"
            
            if [ $? -eq 0 ]; then
                file_size=$(stat -f%z "frame_at_${timestamp}s.jpg" 2>/dev/null || stat -c%s "frame_at_${timestamp}s.jpg" 2>/dev/null)
                echo -e "${GREEN}  图片已保存: frame_at_${timestamp}s.jpg (${file_size}字节)${NC}"
            fi
        fi
        
        # 保存响应到文件
        echo "$response" | python3 -m json.tool > "response_${timestamp}s.json" 2>/dev/null
        echo "  响应已保存: response_${timestamp}s.json"
        
        return 0
    else
        echo -e "${RED}截取失败${NC}"
        echo "响应: $response"
        return 1
    fi
}

# 测试默认参数（第2秒）
test_default_frame() {
    echo -e "${YELLOW}测试默认参数（第2秒）...${NC}"
    
    if [ ! -f "$TEST_VIDEO" ]; then
        echo -e "${RED}测试视频不存在${NC}"
        return 1
    fi
    
    response=$(curl -s -X POST "$BASE_URL/api/video/extract-frame" \
        -F "file=@$TEST_VIDEO")
    
    if echo "$response" | grep -q '"success":true'; then
        timestamp=$(echo "$response" | grep -o '"timestamp":[0-9]*\.\?[0-9]*' | cut -d':' -f2)
        echo -e "${GREEN}默认截取第 $timestamp 秒成功！${NC}"
        return 0
    else
        echo -e "${RED}默认截取失败${NC}"
        return 1
    fi
}

# 主函数
main() {
    echo "========================================"
    echo "AI Video Parser - 视频帧截取功能测试"
    echo "========================================"
    
    # 1. 创建测试视频
    create_test_video
    if [ $? -ne 0 ]; then
        exit 1
    fi
    
    # 2. 检查服务状态
    check_service
    if [ $? -ne 0 ]; then
        exit 1
    fi
    
    echo ""
    
    # 3. 测试不同时间点
    timestamps=("0.0" "1.0" "2.0" "5.0" "9.0")
    results=()
    
    for timestamp in "${timestamps[@]}"; do
        test_extract_frame "$timestamp"
        results+=($?)
        echo ""
        sleep 1  # 避免请求过快
    done
    
    # 4. 测试默认参数
    test_default_frame
    results+=($?)
    
    echo ""
    echo "========================================"
    echo "测试总结:"
    echo "========================================"
    
    # 统计结果
    passed=0
    total=${#results[@]}
    
    for result in "${results[@]}"; do
        if [ $result -eq 0 ]; then
            passed=$((passed + 1))
        fi
    done
    
    echo "测试总数: $total"
    echo "通过数: $passed"
    
    if [ $passed -eq $total ]; then
        echo -e "${GREEN}🎉 所有测试通过！${NC}"
    else
        echo -e "${YELLOW}⚠️  有 $((total - passed)) 个测试失败${NC}"
    fi
    
    echo ""
    echo "生成的测试文件:"
    ls -la *.json *.jpg 2>/dev/null || echo "无"
    
    echo ""
    echo "清理测试文件？(y/n)"
    read -r cleanup
    
    if [ "$cleanup" = "y" ]; then
        rm -f *.json *.jpg
        echo "测试文件已清理"
    fi
    
    # 保留测试视频以便后续使用
    echo ""
    echo "测试视频保留在: $TEST_VIDEO"
    echo "下次测试可直接使用"
}

# 运行主函数
main